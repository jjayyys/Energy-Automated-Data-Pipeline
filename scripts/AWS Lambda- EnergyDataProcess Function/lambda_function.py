import json
import boto3
import pandas as pd
import io
import pg8000.native
import datetime

s3 = boto3.client('s3')

# --- CONFIGURATION ---
# ใช้ค่า Config ตามที่คุณระบุมา
DB_HOST = "energydb.c3jilifoct95.us-east-1.rds.amazonaws.com"
DB_USER = "postgres"
DB_PASS = "postgres"
DB_NAME = "postgres" # ถ้า Connect ไม่ได้ ให้ลองเปลี่ยนเป็น "postgres"

def lambda_handler(event, context):
    try:
        # 1. ดึงข้อมูลจาก Event (S3 Trigger)
        bucket = event['Records'][0]['s3']['bucket']['name']
        key = event['Records'][0]['s3']['object']['key']
        print(f"📥 Processing File: {key} from Bucket: {bucket}")
        
        # 2. อ่านไฟล์จาก S3
        obj = s3.get_object(Bucket=bucket, Key=key)
        body = obj['Body'].read()
        
        # 3. โหลดข้อมูลเข้า Pandas DataFrame (รองรับทั้ง CSV และ JSON)
        if key.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(body))
        elif key.endswith('.json'):
            df = pd.read_json(io.BytesIO(body))
        else:
            print("⚠️ Skipping: File format not supported.")
            return {'statusCode': 200, 'body': 'Skipped'}

        # ==========================================
        # 🧹 STEP 4: DATA PREPARATION & CLEANSING
        # ==========================================

        # 4.1 Identify Department (ระบุแผนกจากชื่อไฟล์)
        filename_lower = key.lower()
        if 'production' in filename_lower:
            dept = 'Production'
        elif 'maintenance' in filename_lower:
            dept = 'Maintenance'
        else:
            dept = 'General'
        df['department'] = dept

        # 4.2 Normalize Columns (ทำชื่อคอลัมน์ให้เป็นตัวเล็กทั้งหมด)
        df.columns = df.columns.str.lower()
        
        # 4.3 Rename Columns (เปลี่ยนชื่อให้ตรงกับ Database)
        # Mapping: ชื่อในไฟล์ -> ชื่อใน Database
        rename_map = {
            'date': 'timestamp',
            'co2(tco2)': 'co2_emission',
            'usage_kwh': 'usage_kwh' # เขียนไว้เพื่อความชัดเจน
        }
        df.rename(columns=rename_map, inplace=True)

        # 4.4 Validate Columns (เช็คว่ามีคอลัมน์ครบไหม)
        required_cols = ['timestamp', 'usage_kwh', 'co2_emission']
        if not all(col in df.columns for col in required_cols):
            missing = list(set(required_cols) - set(df.columns))
            raise ValueError(f"❌ Missing required columns: {missing}")

        # 4.5 Clean 'usage_kwh' (จัดการข้อมูลขยะและแปลง Type)
        if df['usage_kwh'].dtype == object:
            # ลบคำว่า " kWh" หรือ text อื่นๆ ออก
            df['usage_kwh'] = df['usage_kwh'].astype(str).str.replace(' kWh', '', regex=False)
        
        # แปลงเป็นตัวเลข (ถ้าแปลงไม่ได้ให้เป็น NaN) แล้วเติม 0
        df['usage_kwh'] = pd.to_numeric(df['usage_kwh'], errors='coerce').fillna(0.0)

        # 4.6 Clean 'co2_emission'
        df['co2_emission'] = pd.to_numeric(df['co2_emission'], errors='coerce').fillna(0.0)

        # 4.7 Handle Date/Timestamp (จัดการ format วันที่ให้ PostgreSQL อ่านออก)
        # แปลง DD/MM/YYYY HH:MM -> YYYY-MM-DD HH:MM:SS
        df['timestamp'] = pd.to_datetime(df['timestamp'], dayfirst=True, errors='coerce')
        
        # 4.8 Filter Outliers (ตัดค่าที่สูงเกินจริง)
        # สมมติ: ค่าไฟไม่ควรเกิน 5000 kWh ต่อรอบ
        rows_before = len(df)
        df = df[df['usage_kwh'] < 5000]
        df = df[df['usage_kwh'] >= 0] # ค่าติดลบก็ไม่ควรมี
        rows_after = len(df)
        print(f"🧹 Outliers removed: {rows_before - rows_after} rows")

        print(f"✅ Data Cleaned! Ready to insert {len(df)} rows.")

        # ==========================================
        # 💾 STEP 5: INSERT TO DATABASE (pg8000)
        # ==========================================
        
        conn = pg8000.native.Connection(
            user=DB_USER,
            password=DB_PASS,
            host=DB_HOST,
            database=DB_NAME
        )

        # Query แบบ Parameterized (ปลอดภัยจาก SQL Injection)
        insert_query = """
            INSERT INTO energy_data (timestamp, department, usage_kwh, co2_emission, source_file)
            VALUES (:ts, :dept, :kwh, :co2, :src)
        """

        count = 0
        for _, row in df.iterrows():
            # ตรวจสอบว่า timestamp ไม่ใช่ NaT (Not a Time) ก่อน insert
            if pd.isna(row['timestamp']):
                continue

            params = {
                'ts': row['timestamp'],
                'dept': row['department'],
                'kwh': float(row['usage_kwh']),
                'co2': float(row['co2_emission']),
                'src': key
            }
            conn.run(insert_query, **params)
            count += 1

        conn.close()
        print(f"🚀 Success! Inserted {count} rows into Database.")
        return {'statusCode': 200, 'body': f'Success: Inserted {count} rows'}

    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        raise e