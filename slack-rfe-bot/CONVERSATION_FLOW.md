# Sample Conversation Flow

## What the Slack conversation looks like end-to-end

---

### Step 1: User uploads RFE PDF

```
[Paralegal]  📎 uploads: "USCIS_RFE_Notice_WAC2390112345.pdf"

[RFE Bot]    ⏳ Processing your document...
[RFE Bot]    ⏳ Downloaded. Parsing PDF with Reducto...
[RFE Bot]    ⏳ Parsed. Analyzing RFE with AI...
```

### Step 2: Bot responds with analysis

```
[RFE Bot]    📄 RFE Analysis Complete
             Petition Type: H-1B
             Receipt #: WAC-23-901-12345
             ⚠️ Response Deadline: March 15, 2025

             🔍 3 Deficiencies Identified:

             1. Specialty Occupation
                USCIS Concern: USCIS questions whether the position qualifies
                as a specialty occupation requiring a bachelor's degree.

             2. Beneficiary Qualifications
                USCIS Concern: Insufficient evidence that the beneficiary
                possesses the required degree or equivalent.

             3. Employer-Employee Relationship
                USCIS Concern: Insufficient documentation of the petitioner's
                right to control the beneficiary's work.

             📋 Documents to Collect:

             🔴 1. Expert Opinion Letter
                Source: expert | Letter from academic expert confirming the
                position requires specialized knowledge at minimum bachelor's level
             🔴 2. Detailed Job Description
                Source: employer | Comprehensive description of daily duties,
                tools used, minimum requirements, and why a degree is required
             🔴 3. Degree Evaluation (if foreign degree)
                Source: client | NACES-member credential evaluation of
                beneficiary's foreign degree showing US equivalency
             🟠 4. Organizational Chart
                Source: employer | Shows reporting structure and where the
                position fits within the company
             🟠 5. Employment Contract / Offer Letter
                Source: employer | Signed contract showing terms, duties,
                supervision, and work location
             ⚪ 6. Past RFE Approvals (similar positions)
                Source: attorney | Prior H-1B approvals for similar positions
                at the same or similar companies

             ⬆️ Upload each document as a PDF in this thread. I'll track
             what's been received and let you know when we're ready to
             draft the response.

             💡 Strategy Notes: Focus on the specialty occupation issue first.
             The expert letter is the strongest evidence for this type of RFE.
```

### Step 3: User uploads a supporting document

```
[Paralegal]  📎 uploads: "Expert_Opinion_Dr_Smith.pdf"

[RFE Bot]    ⏳ Processing your document...
[RFE Bot]    ⏳ Parsing Expert_Opinion_Dr_Smith.pdf...
[RFE Bot]    ⏳ Checking document completeness...

[RFE Bot]    📋 Document Collection Update:

             Received:
               ✅ Expert_Opinion_Dr_Smith.pdf
                  Covers specialty occupation deficiency. The letter
                  comprehensively addresses degree requirements.

             Still Needed:
               🔴 Detailed Job Description (from employer)
               🔴 Degree Evaluation (from client)
               🟠 Organizational Chart (from employer)
               🟠 Employment Contract / Offer Letter (from employer)
               ⚪ Past RFE Approvals (from attorney)

             ⬆️ Upload remaining documents in this thread.
```

### Step 4: More documents are uploaded

```
[Paralegal]  📎 uploads: "Job_Description_Software_Engineer.pdf"

[RFE Bot]    📋 Document Collection Update:

             Received:
               ✅ Expert_Opinion_Dr_Smith.pdf
               ✅ Job_Description_Software_Engineer.pdf
                  Addresses specialty occupation. Includes daily duties
                  and degree requirements.

             Still Needed:
               🔴 Degree Evaluation (from client)
               🟠 Organizational Chart (from employer)
               🟠 Employment Contract / Offer Letter (from employer)

             ⬆️ Upload remaining documents in this thread.
```

```
[Paralegal]  📎 uploads: "Degree_Eval_WES.pdf"
[Paralegal]  📎 uploads: "Org_Chart.pdf"
[Paralegal]  📎 uploads: "Employment_Contract.pdf"

             (Bot processes each one, updating the checklist)

[RFE Bot]    📋 Document Collection Update:

             Received:
               ✅ Expert_Opinion_Dr_Smith.pdf
               ✅ Job_Description_Software_Engineer.pdf
               ✅ Degree_Eval_WES.pdf
               ✅ Org_Chart.pdf
               ✅ Employment_Contract.pdf

             Still Needed:
               (none critical)

             🚀 Ready to draft the response letter!
             Type `draft` in this thread to generate it.
```

### Step 5: User triggers the response draft

```
[Paralegal]  draft

[RFE Bot]    ⏳ Drafting RFE response letter... This may take a moment.
[RFE Bot]    ✅ Response letter drafted!
```

### Step 6: Bot delivers the response letter

```
[RFE Bot]    📎 uploads: "rfe_response.md"
             Here is the drafted RFE response letter:
```

The uploaded file contains:

```markdown
# Response to Request for Evidence
## Receipt Number: WAC-23-901-12345

**Petitioner:** [Company Name]
**Beneficiary:** [Beneficiary Name]
**Classification:** H-1B Specialty Occupation

---

## I. Introduction

On behalf of the Petitioner, [Company Name], we respectfully submit
this response to the Request for Evidence (RFE) issued on [date]
regarding the above-referenced H-1B petition. As demonstrated below,
the Petitioner has established that the position qualifies as a
specialty occupation and that the Beneficiary is qualified to perform
the duties of the position.

## II. Factual Background

[Company description, beneficiary background, position overview]

## III. Response to Deficiencies

### A. The Position Qualifies as a Specialty Occupation

The position of Software Engineer at [Company] meets all four criteria
under 8 CFR § 214.2(h)(4)(ii) for a specialty occupation...

**Exhibit A: Expert Opinion Letter from Dr. Smith**
Dr. Smith, a tenured professor of Computer Science at [University],
confirms that the position requires theoretical and practical
application of a body of highly specialized knowledge...

**Exhibit B: Detailed Job Description**
The attached job description demonstrates that the daily duties require
application of specialized knowledge in [specific areas]...

### B. The Beneficiary is Qualified

**Exhibit C: WES Credential Evaluation**
The World Education Services evaluation confirms that the Beneficiary's
[foreign degree] is equivalent to a U.S. Bachelor's degree in
Computer Science...

### C. Valid Employer-Employee Relationship

**Exhibit D: Organizational Chart**
The attached organizational chart demonstrates a clear reporting
structure...

**Exhibit E: Employment Contract**
The signed employment contract establishes the Petitioner's right to
control the Beneficiary's work, including supervision, work location,
and terms of employment...

## IV. Conclusion

Based on the foregoing evidence, the Petitioner has overcome each
deficiency identified in the RFE. We respectfully request that USCIS
approve this H-1B petition.

---

*Respectfully submitted,*
*[Attorney Name]*
*[Firm Name]*

## Exhibit List
- Exhibit A: Expert Opinion Letter (Dr. Smith)
- Exhibit B: Detailed Job Description
- Exhibit C: WES Credential Evaluation
- Exhibit D: Organizational Chart
- Exhibit E: Employment Contract
```

---

## Quick Reference

| User Action | Bot Response |
|---|---|
| Upload PDF (no existing thread) | Analyze RFE, list deficiencies + needed docs |
| Upload PDF (in RFE thread) | Parse as supporting doc, update checklist |
| Type `draft` in thread | Generate full response letter |
| Upload non-PDF | Ignored silently |

## States

```
rfe_uploaded  →  User uploads initial RFE PDF
awaiting_docs →  Bot analyzed RFE, waiting for supporting docs
ready_to_draft → All critical docs uploaded
drafted       →  Response letter generated
```
