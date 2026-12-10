# Transfer Impact Assessment (TIA)

**Document ID:** TIA-20260223-AMAZON W  
**Date:** 23 February 2026  
**Version:** 1.0

---

## 1. PARTIES

### Data Exporter
- **Name:** Demo Organization
- **Role:** Controller

### Data Importer
- **Name:** Amazon Web Services
- **Address:** 410 Terry Avenue North, Seattle, WA 98109-5210
- **Role:** Processor

---

## 2. TRANSFER OVERVIEW

**Description:** Transfer of personal data for service provision including hosting, authentication, and support services.

**Legal Mechanism:** scc_module_two  
**Mechanism Details:** Standard Contractual Clauses Module Two (Controller to Processor)

**Countries Involved:** Singapore, European Union

**Onward Transfers:** Yes  
**Onward Transfer Countries:** Singapore, United States

---

## 3. SYSTEMATIC DESCRIPTION OF PROCESSING

**Circumstances:** Cloud-based database and tooling services for web and mobile application development

### Purposes of Processing
1. **Provision of hosting services** - Database hosting and infrastructure services
2. **User authentication and access management** - Authentication services for authorized users
3. **IT and customer support** - Technical support and customer service
4. **Service analytics and improvement** - Analytics to improve service quality

### Data Categories
- authentication
- communications
- contact
- content
- metadata
- technical
- usage

### Technical and Organizational Measures

**Transit Security:**
- All network communication conducted over encrypted links (TLS 1.2, modern ciphersuites)
- Traffic flow logs retained for retroactive analysis
- Only pre-approved and secure means of communication exposed by firewalls

**Rest Security:**
- Data encrypted at rest using AES-256 algorithms
- Encryption keys generated per project
- Keys protected using FIPS 140-2 compliant HSMs
- Regular key rotation and access logging

---

## 4. REGULATORY FRAMEWORK

### Jurisdictions Covered
- Singapore
- United States

### Legal Frameworks

#### Criminal Procedure Code (CPC) (Singapore)
- **Type:** law_enforcement
- **Risk Level:** medium
- **Description:** Grants authorities broad powers to seize, access and decrypt data in connection with criminal investigations.

**Safeguards:**
- Court order requirements
- Judicial oversight
- Appeal mechanisms

**Redress Mechanisms:**
- Judicial review
- Appeals to Minister or designated panel

#### Personal Data Protection Act (PDPA) (Singapore)
- **Type:** data_protection
- **Risk Level:** low
- **Description:** Singapore's primary data protection legislation setting baseline standards for personal data protection.

**Safeguards:**
- Consent requirements
- Purpose limitation
- Data minimization
- Security obligations

**Redress Mechanisms:**
- Complaints to Personal Data Protection Commission (PDPC)
- PDPC enforcement actions
- Private right of action for damages

#### Executive Order 12333 (United States)
- **Type:** surveillance
- **Risk Level:** low
- **Description:** Authorizes U.S. intelligence agencies to conduct surveillance outside the United States. Does not authorize compelled disclosure by companies.

**Safeguards:**
- PPD-28 restrictions on bulk collection
- Minimization of personal information
- Least intrusive collection techniques
- Attorney General approved procedures

**Redress Mechanisms:**
- Limited direct redress
- Dependent on voluntary cooperation

#### Executive Order 14086 (United States)
- **Type:** data_protection
- **Risk Level:** low
- **Description:** Enhancing Safeguards for United States Signals Intelligence Activities. Addresses Schrems II concerns.

**Safeguards:**
- Binding safeguards limiting access to necessary and proportionate
- Enhanced oversight of intelligence activities
- Independent redress mechanism via DPRC

**Redress Mechanisms:**
- Two-layer redress mechanism
- Independent Data Protection Review Court
- Binding authority on resolution

#### FISA Section 702 (United States)
- **Type:** surveillance
- **Risk Level:** medium
- **Description:** Foreign Intelligence Surveillance Act Section 702 allows U.S. intelligence agencies to conduct targeted surveillance of non-U.S. persons located outside the United States.

**Safeguards:**
- Judicial oversight by Foreign Intelligence Surveillance Court
- Certification requirements for targeting
- Minimization procedures
- EO 14086 redress mechanism

**Redress Mechanisms:**
- Data Protection Review Court (DPRC)
- Civil cause of action for compensatory damages
- Injunction against unlawful orders
- Challenge to legality of surveillance

---

## 5. RISK ASSESSMENT

**Overall Risk Level:** Medium  
**Overall Risk Score:** 32/100

### Individual Assessments

**TRANSFER - subprocessor (ID: 10)**
- Risk Score: 30/100
- Risk Level: medium
- Residual Risk: 15/100

**Risk Factors:**
- Jurisdiction (medium): Singapore PDPA with some surveillance laws
- Data sensitivity (medium): Operational and support data
- Legal framework (low): Comprehensive PDPA with enforcement
- Volume (low): Limited data volume

**TRANSFER - subprocessor (ID: 1)**
- Risk Score: 35/100
- Risk Level: medium
- Residual Risk: 20/100

**Risk Factors:**
- Jurisdiction (medium): US jurisdiction with FISA 702
- Data sensitivity (high): Hosts customer databases
- DPF certification (low): Certified to EU-US DPF
- Encryption (low): Strong encryption at rest and in transit

---

## 6. CONCLUSION

**Conclusion:** Favorable - Transfer can proceed with standard safeguards

**Recommendation:** Proceed with transfer under documented safeguards

### Key Points
- EU-U.S. Data Privacy Framework provides adequate protection for US transfers
- Executive Order 14086 addresses concerns raised in Schrems II
- Singapore PDPA provides comprehensive protection framework
- All subprocessors have appropriate certifications and safeguards
- Residual risks are acceptable with implemented mitigating measures

**Review Schedule:** Quarterly review recommended given medium risk profile  
**Next Review Date:** 2026-05-23

---

## 7. APPENDICES

### Subprocessor Inventory
**Total Count:** 10  
**DPF Certified:** 7

**By Jurisdiction:**
- United States: 9
- Singapore: 1

### Data Processing Inventory
**Total Activities:** 4

---

*Generated by Hybrid VCS Compliance System*  
*Document Status: Draft*
