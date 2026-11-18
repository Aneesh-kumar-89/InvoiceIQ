<div align="center">

<img src="assets/invoiceiq-hero.png" alt="InvoiceIQ pixel-art product banner" width="100%">

# InvoiceIQ
### AI-Powered Invoice Processing & Management Platform

**Extract · Validate · Reconcile · Analyze**

[Product Overview](#product-overview) · [Capabilities](#capabilities) · [Architecture](#architecture) · [Technology](#technology) · [Setup](#getting-started) · [Acquisition](#acquisition)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=for-the-badge&logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Deployment-2496ED?style=for-the-badge&logo=docker)
![MVP](https://img.shields.io/badge/Status-Functional%20MVP-8A2BE2?style=for-the-badge)

</div>

---

<a id="product-overview"></a>
## The product

InvoiceIQ is a full-stack invoice processing and management platform designed to simplify the work that happens after a business receives an invoice. It combines document upload, OCR-based extraction, structured invoice data, validation, reconciliation workflows, supplier management, and reporting in one application.

**The objective:** reduce repetitive invoice handling, make inconsistencies easier to identify, and give teams a more organized view of their invoice operations.

> **Product status:** Functional MVP / prototype. It is intended for demonstration, evaluation, acquisition, and further development; it is not represented as a production-hardened accounting system.

<div align="center">

| 📄 PROCESS | 🛡️ VALIDATE | 🔄 RECONCILE | 📊 ANALYZE |
|:---:|:---:|:---:|:---:|
| Extract invoice information | Check data consistency | Identify discrepancies | Review business information |

</div>

---

## Product preview

Add genuine screenshots captured from the running InvoiceIQ application to `assets/`. The image above is decorative branding artwork, not a screenshot of the live product.

| Screen | What to show |
|---|---|
| **Dashboard** | Invoice overview, totals, status and analytics |
| **Invoice processing** | Uploaded invoice alongside extracted fields |
| **Validation** | Validation results and reconciliation review |
| **Suppliers** | Supplier records and invoice history |

*These are the four screenshots to add after capturing the real application. The decorative hero artwork above is not a live product screenshot.*

---

<a id="capabilities"></a>
## Capabilities

<details open>
<summary><strong>🧾 Invoice intake and extraction</strong></summary>

- Upload invoice documents for processing
- OCR-based text extraction
- Structured invoice information extraction
- Supplier and customer information handling
- Invoice number, date, line-item, and amount processing
- Review and correction workflows

</details>

<details>
<summary><strong>🛡️ Validation and tax checks</strong></summary>

- Invoice data consistency checks
- GST-related validation logic
- CGST, SGST, and IGST reconciliation rules
- Tax and total consistency checks
- Validation warnings for manual review

</details>

<details>
<summary><strong>🔄 Reconciliation and duplicate detection</strong></summary>

- Invoice reconciliation workflows
- Duplicate invoice detection
- Invoice status tracking
- Review and approval workflows
- Data consistency checks

</details>

<details>
<summary><strong>📊 Business management</strong></summary>

- Dashboard and analytics
- Supplier management
- Invoice history
- Reporting and exports
- Multi-organization support
- Authentication and role-based access control

</details>

<details>
<summary><strong>🐳 Deployment</strong></summary>

- Docker-based services
- Docker Compose orchestration
- Frontend and backend containers
- PostgreSQL integration
- Nginx-based frontend serving

</details>

---

## Why InvoiceIQ?

| Business challenge | InvoiceIQ approach |
|---|---|
| Repetitive invoice data entry | OCR and structured extraction workflows |
| Inconsistent invoice information | Validation and consistency checks |
| Tax discrepancies | GST-related reconciliation rules |
| Duplicate documents | Duplicate detection |
| Disorganized supplier records | Supplier management |
| Limited invoice visibility | Dashboard and reporting workflows |

---

<a id="architecture"></a>
## Architecture

```mermaid
flowchart LR
    U[Business User] --> FE[React Web Application]
    FE --> API[FastAPI Backend]
    API --> AUTH[Authentication and RBAC]
    API --> DB[(PostgreSQL)]
    API --> UPLOAD[Invoice Upload]
    UPLOAD --> OCR[OCR and Document Parsing]
    OCR --> EXTRACT[Structured Extraction]
    EXTRACT --> VALIDATE[Validation Engine]
    VALIDATE --> RECON[Reconciliation and Duplicate Checks]
    RECON --> REVIEW[Review Workflow]
    REVIEW --> REPORTS[Dashboard and Reports]
```

---

<a id="technology"></a>
## Technology

| Layer | Technology |
|---|---|
| Web application | React |
| Frontend language | TypeScript |
| Backend | Python |
| API framework | FastAPI |
| Database | PostgreSQL |
| OCR | Tesseract OCR |
| Web server | Nginx |
| Containerization | Docker |
| Orchestration | Docker Compose |

---

## Engineering highlights

**Full-stack application:** Separate frontend and backend services connected through an API-based architecture.

**Invoice processing pipeline:** Document upload, OCR, structured extraction, validation, and reconciliation workflows.

**Validation logic:** Rule-based checks for invoice data consistency and GST-related tax logic.

**Organization foundation:** Organization-aware workflows, authentication, and role-based access control.

**Containerized deployment:** Docker Compose configuration to run the application services together.

---

## Repository structure

```text
InvoiceIQ/
├── backend/                 # FastAPI application
├── frontend/                # React + TypeScript application
├── scripts/                 # Utility and maintenance scripts
├── docker-compose.yml       # Multi-service deployment
├── .env.example             # Environment template
├── assets/                  # README branding and product screenshots
└── README.md
```

*Adjust this high-level tree to match the exact repository contents before publishing.*

---

<a id="getting-started"></a>
## Getting started

### Requirements

- Git
- Docker Desktop
- Docker Compose

### 1. Clone

```bash
git clone https://github.com/Aneesh-kumar-89/InvoiceIQ.git
cd InvoiceIQ
```

### 2. Configure environment

```bash
cp .env.example .env
```

Configure the environment values required by your installation. Never commit real credentials, API keys, passwords, tokens, or production environment files.

### 3. Build and run

```bash
docker compose up --build -d
```

### 4. Check services

```bash
docker compose ps
```

### 5. Open the application

Check the port mappings in `docker-compose.yml`. The local setup has commonly used these addresses:

- Frontend: `http://localhost:8080`
- Backend: `http://localhost:8000`

The configured ports may differ by environment.

### Stop

```bash
docker compose down
```

> `docker compose down -v` also removes persistent volumes and may delete local database data.

---

## Testing

Automated tests cover core application functionality. Run the test suite using the commands configured in the project; for a Python backend, a typical command is:

```bash
pytest
```

Test results depend on environment configuration, installed dependencies, and available services.

---

## Project status and roadmap

**Current stage: Functional MVP / prototype.**

Further development opportunities:

- [ ] Public cloud demo deployment
- [ ] Production security hardening
- [ ] Expanded invoice-format support
- [ ] Improved OCR accuracy
- [ ] External AI-provider configuration and verification
- [ ] Monitoring, backups, and observability
- [ ] Customer-specific integrations
- [ ] Expanded analytics and reporting

---

<a id="acquisition"></a>
## Acquisition and development opportunities

InvoiceIQ may be suitable for source-code acquisition, SaaS product development, business-specific customization, integration into existing accounting or ERP workflows, or further development by a software team.

Commercial terms, source-code transfer, licensing, and support arrangements are subject to agreement.

---

## Security and demo notice

- Never commit `.env` files or credentials.
- Use environment variables for secrets.
- Do not upload real financial documents to an unsecured demo environment.
- External AI-provider integrations require provider credentials and configuration; credentials are not included in the repository.
- Production use requires security review, testing, monitoring, backups, and appropriate access controls.

---

<div align="center">

<img src="assets/invoiceiq-logo.svg" alt="InvoiceIQ logo" width="84">

### InvoiceIQ
**Extract. Validate. Reconcile. Analyze.**

Built by Aneesh Kumar

</div>
```
