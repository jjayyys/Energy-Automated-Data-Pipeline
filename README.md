
# Automated Energy Data Pipeline for Sustainability (Net Zero)

DE331 Project: Introduction to Cloud Computing + Data Engineering > Team MyMelody

# 📖 Project Overview

This project implements a fully Automated Data Pipeline on AWS designed to support a medium-to-large industrial organization in achieving its Net Zero carbon emission goals.

By leveraging a serverless, event-driven architecture, this solution solves the critical challenge of fragmented and "dirty" energy usage data. It automates the ingestion, cleaning, and storage processes, transforming raw data from various departments into reliable insights for ESG reporting and strategic decision-making.

# 🏢 Business Scenario & Problem Statement

**The Scenario**

A manufacturing company has high energy consumption and a strategic goal to reduce carbon emissions (Net Zero) within 5 years. To achieve this, executives need accurate, near-real-time data to track progress.

**The Problems (Pain Points)**
1. Data Silos: Energy, waste, and carbon data are scattered across different departments (Production, Maintenance, Waste Management) and stored in various formats (CSV from machines, JSON from API meters).
2. Dirty Data: Data formats are inconsistent (e.g., units in grams vs. tons), contain missing values, or have data type errors, leading to inaccurate analysis.
3. Manual Processes: Engineers spend days manually cleaning datasets before they can be used. This delay prevents near-real-time monitoring.
4. Reliability Risks: Inconsistent data jeopardizes the credibility of ESG reports presented to shareholders and investors

# 💡 Solution
We engineered a Serverless Automated Data Pipeline on AWS that follows the Well-Architected Framework.
- Centralized Storage: Uses Amazon S3 as a Data Lake to consolidate files from all sources.
- Event-Driven Automation: Eliminates manual triggers. The moment a file lands in S3, the processing logic starts automatically.
- Automated Cleansing: AWS Lambda functions automatically handle unit conversion, validation, and outlier filtering.
- Structured Storage: Clean data is stored in a relational database (Amazon RDS PostgreSQL) for easy querying by BI tools.

# 🛠 Tech Stack
| Component | AWS Service | Description |
|---|---|---|
| Ingestion / Storage | Amazon S3 | Landing zone for raw data files (CSV, JSON). Acts as the Data Lake. |
| Compute / Processing | AWS Lambda | Serverless compute service running Python code to parse, clean, and transform data. |
| Orchestration | S3 Event Notifications | Triggers the Lambda function immediately upon file upload. |
| Database | Amazon RDS | Managed PostgreSQL database to store the final structured, clean data. |
| Monitoring | Amazon CloudWatch | Provides logs and metrics to monitor pipeline health and debugging. |
| Error Handling | Amazon SQS | Dead-Letter Queue (DLQ) to capture failed events for retry/analysis. |

**Libraries used in Lambda:**
* pg8000: For connecting to the PostgreSQL database.
* python-dateutil: For robust date parsing.
* json & csv: For parsing raw file formats.

# ⚙️ How It Works (Architecture Flow)
The pipeline follows a 5-step process:
1. **Ingestion (Import):**
* Raw data files (e.g., production_energy_data_dirty.csv, maintenance_energy_data_dirty.json) are uploaded to a specific Amazon S3 Bucket.

2. **Trigger (Automation):**
* The upload event (s3:ObjectCreated:*) triggers an S3 Event Notification.
* This notification invokes the AWS Lambda function.

3. **Cleansing (Processing):**
* The Lambda function reads the file content from S3.
* It performs data validation and transformation:
    * Unit Conversion: Standardizes units (e.g., converts 'g' to 'kg').
    * Handling Missing Values: Fills or flags null values.
    * Format Correction: Ensures dates and numbers are in the correct format.

4. Storage (Database):
    * The processed, clean data is written into the Amazon RDS (PostgreSQL) database tables.

5. Reporting (Analysis):
    * Business Intelligence tools (like Amazon QuickSight or Power BI) or executives can query the RDS database directly to generate dashboards and ESG reports.

**Error Handling**

If the Lambda function encounters an error (e.g., a corrupted file), the event is sent to an SQS Dead-Letter Queue (DLQ). This prevents the pipeline from stalling and allows engineers to investigate specific bad files without losing data.

# 📂 Repository Structure
```
.
├── dataset/                    # Sample raw data files
│   ├── Steel_industry_data.csv
│   ├── maintenance_energy_data_dirty.json
│   └── production_energy_data_dirty.csv
├── diagram/                    # Architecture diagrams
│   └── energy_pipeline.mmd     # Mermaid diagram source
├── scripts/                    # Source code
│   └── lambda_function.py      # Main processing logic for AWS Lambda
├── DE331_MyMelody-Report.pdf   # Full project report
└── README.md                   # Project documentation
```

# 🚀 Future Improvements
* Infrastructure as Code (IaC): Implement Terraform or AWS CloudFormation to deploy the stack automatically.
* BI Dashboard: Connect Amazon QuickSight to visualize the stored data.
* Advanced Analytics: Use AWS Glue for more complex ETL jobs if data volume grows to Petabyte scale.
