# CloudOps NOC Automation V2.0

## High-Level Design (HLD)

---

## 1. Document Information

| Item              | Details                 |
| ----------------- | ----------------------- |
| **Document Name** | High-Level Design (HLD) |
| **Project**       | CloudOps NOC Automation |
| **Version**       | 2.0                     |
| **Prepared By**   | Sujith                  |
| **Date**          | August 2026             |
| **Status**        | Final                   |

---

# 2. Overview

The **CloudOps NOC Automation V2.0** project is an event-driven AWS cloud operations solution designed to monitor infrastructure incidents and perform controlled operational responses.

The project supports two finalized incident priorities:

| Priority | Incident                 | Operational Response                 |
| -------- | ------------------------ | ------------------------------------ |
| **P1**   | Apache HTTPD unavailable | Automated remediation + verification |
| **P2**   | High EC2 CPU utilization | Automated diagnosis + manual review  |

The architecture follows the operational model:

```text
Detect
   ↓
Classify
   ↓
Decide
   ↓
Act
   ↓
Verify
   ↓
Recover / Escalate
```

Only predefined and recognized alarms are allowed to enter the operational workflow.

---

# 3. Business Objective

The project is designed to reduce unnecessary manual intervention in repetitive operational incidents.

### Business Problem

```text
Repeated Infrastructure Incident
              ↓
Manual Intervention
              ↓
Delayed Remediation
              ↓
Higher MTTR
              ↓
Service Impact
              ↓
Higher Operational Effort
```

### Business Objective

The solution aims to:

* Automatically detect predefined incidents.
* Reduce manual intervention for known failures.
* Reduce Mean Time to Recovery (MTTR).
* Perform controlled P1 remediation.
* Collect diagnostics for P2 incidents.
* Verify automated recovery.
* Prevent uncontrolled automation.
* Notify operators about incident status.
* Escalate incidents that require human investigation.

---

# 4. Solution Scope

The implemented V2.0 solution contains exactly two supported incident severities.

## P1 — HTTPD Failure

```text
HTTPD unavailable
      ↓
Detect
      ↓
Automated Remediation
      ↓
Verification
      ↓
Recovery / Escalation
```

## P2 — High CPU

```text
High CPU
   ↓
Detect
   ↓
Diagnose
   ↓
Collect Evidence
   ↓
Notify
   ↓
Manual Review
```

> **P3 is intentionally outside the finalized V2.0 scope.**

---

# 5. AWS Services

The implemented architecture uses seven AWS services.

| AWS Service             | High-Level Responsibility         |
| ----------------------- | --------------------------------- |
| **Amazon VPC**          | Network foundation                |
| **Amazon EC2**          | Application workload              |
| **Amazon CloudWatch**   | Monitoring and incident detection |
| **AWS Lambda**          | Decision logic and orchestration  |
| **AWS Systems Manager** | Controlled EC2 command execution  |
| **Amazon SNS**          | Notification and escalation       |
| **AWS IAM**             | Authentication and authorization  |

Supporting components running on EC2 include:

* Apache HTTP Server (`httpd`)
* CloudWatch Agent
* SSM Agent

---

# 6. High-Level Architecture

```mermaid
flowchart TB

    USER["User / Browser"]

    subgraph AWS["AWS Cloud"]

        VPC["Amazon VPC<br/>Network Foundation"]

        subgraph EC2["Amazon EC2"]
            HTTPD["Apache HTTPD"]
            CWA["CloudWatch Agent"]
            SSMA["SSM Agent"]
        end

        subgraph CW["Amazon CloudWatch"]
            P1["P1<br/>NOC-cloudops-automate"]
            P2["P2<br/>cpu alert"]
        end

        LAMBDA["AWS Lambda<br/>Incident Classification<br/>& Orchestration"]

        GATE{"Actionable<br/>Alarm Gate"}

        SSM["AWS Systems Manager<br/>Run Command"]

        SNS["Amazon SNS<br/>Notification / Escalation"]

        IAM["AWS IAM<br/>Access Control"]

    end

    OPS["CloudOps Engineer"]

    USER --> VPC
    VPC --> EC2

    HTTPD --> CWA
    CWA --> CW

    EC2 --> CW

    CW --> P1
    CW --> P2

    P1 -->|Direct Alarm Event| LAMBDA
    P2 -->|Alarm Event| LAMBDA

    LAMBDA --> GATE

    GATE -->|P1| SSM
    GATE -->|P2| SSM
    GATE -->|Unknown| IGNORE["Ignore"]

    SSM --> SSMA
    SSMA --> EC2

    LAMBDA --> SNS
    SNS --> OPS

    IAM -.-> LAMBDA
    IAM -.-> EC2
    IAM -.-> SSM
    IAM -.-> SNS
```

---

# 7. High-Level Service Flow

The main operational communication path is:

```text
EC2
 │
 ▼
CloudWatch
 │
 │ Alarm Event
 ▼
Lambda
 │
 ├───────────────┐
 │               │
 ▼               ▼
SSM             SNS
 │               │
 ▼               ▼
EC2        CloudOps Engineer
```

The responsibilities are separated as:

```text
CloudWatch
    ↓
DETECT

Lambda
    ↓
DECIDE

Systems Manager
    ↓
ACT

EC2
    ↓
EXECUTE / VERIFY

SNS
    ↓
NOTIFY / ESCALATE
```

---

# 8. Monitoring Design

CloudWatch provides centralized monitoring and alarm evaluation.

Two alarm paths are implemented.

## P1 Monitoring

```text
HTTPD
   ↓
CloudWatch Agent
   ↓
procstat
   ↓
procstat_lookup_pid_count
   ↓
CloudWatch
   ↓
NOC-cloudops-automate
```

The P1 monitoring path determines whether the HTTPD process is available.

---

## P2 Monitoring

```text
EC2
   ↓
CPUUtilization
   ↓
CloudWatch
   ↓
cpu alert
```

The P2 path monitors high CPU utilization.

Unlike P1, P2 does not automatically perform corrective remediation.

---

# 9. Lambda Decision Design

AWS Lambda acts as the central incident-processing and orchestration component.

High-level Lambda processing:

```text
CloudWatch Alarm Event
          ↓
Read event["alarmData"]
          ↓
Alarm Parsing
          ↓
Check Alarm State
          ↓
Identify Alarm Name
          ↓
Actionable Alarm Gate
          ↓
     ┌────┴────┐
     │         │
 Recognized   Unknown
     │         │
     ▼         ▼
 Process     Ignore
```

The gate prevents unrelated or unsupported alarms from triggering operational automation.

---

# 10. Actionable Alarm Gate

Only approved alarms are actionable.

| Alarm                   | Priority | Allowed Action    |
| ----------------------- | -------- | ----------------- |
| `NOC-cloudops-automate` | P1       | HTTPD remediation |
| `cpu alert`             | P2       | CPU diagnosis     |
| Unknown/Test Alarm      | —        | Ignore            |

An unsupported alarm results in:

```text
Unknown Alarm
     ↓
Lambda Parses Event
     ↓
Alarm Not Recognized
     ↓
IGNORE
     │
     ├── No remediation
     ├── No diagnostic command
     └── No operational action
```

This provides an important safety boundary for the automation.

---

# 11. P1 High-Level Design — HTTPD Recovery

P1 represents a predefined failure with a known controlled recovery action.

```mermaid
flowchart TD

    FAIL["HTTPD Failure"]

    CW["CloudWatch Agent"]

    METRIC["procstat_lookup_pid_count"]

    ALARM["NOC-cloudops-automate<br/>ALARM"]

    LAMBDA["Lambda"]

    GATE["Actionable Alarm Gate"]

    SSM["Systems Manager"]

    RESTART["Restart HTTPD"]

    VERIFY["Verify HTTPD"]

    STABLE["Stability Verification"]

    RESULT{"Stable?"}

    RECOVER["RESOLVED"]

    RETRY["Configured Retry"]

    ESCALATE["ESCALATED"]

    SNS["SNS"]

    OPS["CloudOps Engineer"]

    FAIL --> CW
    CW --> METRIC
    METRIC --> ALARM
    ALARM --> LAMBDA
    LAMBDA --> GATE
    GATE --> SSM
    SSM --> RESTART
    RESTART --> VERIFY
    VERIFY --> STABLE
    STABLE --> RESULT

    RESULT -->|Yes| RECOVER
    RESULT -->|No| RETRY

    RETRY --> VERIFY
    RETRY -->|Persistent Failure| ESCALATE

    RECOVER --> SNS
    ESCALATE --> SNS
    SNS --> OPS
```

### P1 Operational Logic

```text
Known Failure
     +
Known Recovery
     +
Controlled Permission
     =
Automated Remediation
```

P1 performs:

1. Detection
2. Classification
3. Remediation
4. Verification
5. Stability verification
6. Recovery or escalation
7. Notification

---

# 12. P2 High-Level Design — CPU Diagnosis

P2 intentionally follows a different operational model.

```mermaid
flowchart TD

    CPU["High CPU"]

    METRIC["CPUUtilization"]

    ALARM["cpu alert"]

    LAMBDA["Lambda"]

    GATE["Actionable Alarm Gate"]

    SSM["Systems Manager"]

    DIAG["Collect Diagnostics"]

    LOAD["CPU / Load"]

    PROCESS["Top Processes"]

    MEMORY["Memory"]

    REPORT["Diagnostic Result"]

    SNS["SNS"]

    OPS["CloudOps Engineer<br/>Manual Review"]

    CPU --> METRIC
    METRIC --> ALARM
    ALARM --> LAMBDA
    LAMBDA --> GATE
    GATE --> SSM

    SSM --> DIAG

    DIAG --> LOAD
    DIAG --> PROCESS
    DIAG --> MEMORY

    LOAD --> REPORT
    PROCESS --> REPORT
    MEMORY --> REPORT

    REPORT --> SNS
    SNS --> OPS
```

P2 follows:

```text
Abnormal Condition
        ↓
Detection
        ↓
Diagnosis
        ↓
Evidence Collection
        ↓
Notification
        ↓
Human Investigation
```

No automatic CPU remediation is performed.

---

# 13. Why P1 and P2 Are Different

The architecture intentionally separates monitoring from remediation.

### P1

HTTPD failure has:

* Known incident
* Known service
* Known corrective action
* Verifiable recovery state

Therefore:

```text
P1
↓
Automated Remediation
```

### P2

High CPU can have many possible causes:

```text
High CPU
   │
   ├── Application load
   ├── Traffic increase
   ├── Background process
   ├── Misbehaving process
   ├── Configuration issue
   └── Other causes
```

Therefore:

```text
P2
↓
Diagnosis
↓
Human Review
```

This prevents unsafe or unnecessary automated actions.

---

# 14. Systems Manager Design

AWS Systems Manager provides controlled remote command execution.

```text
Lambda
   ↓
AWS SDK / Boto3
   ↓
SSM API
   ↓
AWS Systems Manager
   ↓
SSM Agent
   ↓
EC2
```

For P1:

```text
SSM
 ↓
Restart HTTPD
 ↓
Verify HTTPD
```

For P2:

```text
SSM
 ↓
Collect CPU Diagnostics
 ↓
Return Diagnostic Result
```

Lambda does not directly log in to EC2.

---

# 15. Notification and Escalation Design

Amazon SNS provides operational notifications.

```text
Lambda
   ↓
SNS
   ↓
CloudOps Engineer
```

SNS is used for:

* Incident notification
* Recovery notification
* Diagnostic results
* Remediation result
* Failure notification
* Escalation

SNS is the **notification layer**, while escalation is the **operational decision/process**.

---

# 16. Security Design

Security is implemented through network controls, IAM permissions, and controlled command execution.

```text
NETWORK
VPC + Security Group
        ↓
IDENTITY
IAM
        ↓
DECISION
Lambda Actionable Gate
        ↓
CONTROLLED ACTION
Systems Manager
        ↓
TARGET
EC2
```

### IAM Responsibilities

**Trust Policy**

> Defines who can assume a role.

**Permission Policy**

> Defines what the role is allowed to do.

**Resource-Based Policy**

> Defines access directly on supported AWS resources.

**Explicit Deny**

> Overrides an Allow.

The architecture follows the principle of **least privilege**.

---

# 17. Incident Lifecycle

```mermaid
flowchart LR

    DETECT["Detect"]

    CLASSIFY["Classify"]

    DECIDE["Decide"]

    ACTION{"Incident Type"}

    REMEDIATE["Remediate"]

    DIAGNOSE["Diagnose"]

    VERIFY["Verify"]

    RECOVER["Recover"]

    ESCALATE["Escalate"]

    DETECT --> CLASSIFY
    CLASSIFY --> DECIDE
    DECIDE --> ACTION

    ACTION -->|P1| REMEDIATE
    ACTION -->|P2| DIAGNOSE

    REMEDIATE --> VERIFY

    VERIFY -->|Success| RECOVER
    VERIFY -->|Failure| ESCALATE

    DIAGNOSE --> ESCALATE
```

The lifecycle demonstrates that **automation does not mean automatically fixing every alarm**.

The response depends on the type and safety of the incident.

---

# 18. Failure Handling

## P1 Failure

If HTTPD cannot be successfully recovered:

```text
P1 Remediation
      ↓
Verification Failed
      ↓
Configured Retry
      ↓
Still Failed
      ↓
ESCALATION
      ↓
SNS
      ↓
CloudOps Engineer
```

---

## P2

P2 automatically gathers diagnostic evidence but leaves corrective remediation to operational review.

```text
High CPU
   ↓
Diagnosis
   ↓
Diagnostic Result
   ↓
SNS
   ↓
Manual Investigation
```

---

## Unknown Alarm

```text
Unknown Alarm
     ↓
Actionable Gate
     ↓
IGNORE
```

No remediation is performed.

---

# 19. Operational Responsibility Model

| Component             | Responsibility                  |
| --------------------- | ------------------------------- |
| **CloudWatch**        | Detect                          |
| **Lambda**            | Parse, classify and decide      |
| **Systems Manager**   | Execute                         |
| **EC2 / Agents**      | Workload and command target     |
| **SNS**               | Notify                          |
| **IAM**               | Authorize                       |
| **CloudOps Engineer** | Investigate/escalated incidents |

This creates clear separation between:

```text
Detection
   ↓
Decision
   ↓
Execution
   ↓
Verification
   ↓
Notification
   ↓
Human Escalation
```

---

# 20. Design Principles

The HLD follows several important operational principles.

### Event-Driven Architecture

Actions begin when operational events occur.

```text
Event
 ↓
Decision
 ↓
Action
```

### Controlled Automation

Only recognized incidents can execute approved automation.

### Separation of Monitoring and Remediation

Detection does not automatically mean remediation.

### Human-in-the-Loop

Unknown, unsafe, diagnostic, or unresolved incidents remain available for human investigation.

### Verification

Remediation is not considered successful until the result is verified.

### Least Privilege

AWS services receive only the permissions required to perform their responsibilities.

---

# 21. Current Limitations

The V2.0 HLD intentionally remains within the current project scope.

* Single EC2 workload.
* Single-AZ architecture.
* No Multi-AZ high availability.
* No Auto Scaling.
* No load balancer.
* No automated infrastructure replacement.
* P1 remediation is limited to predefined HTTPD failures.
* P2 is diagnostic-only.
* P3 is intentionally excluded.
* No complete disaster recovery implementation.
* No centralized backup/restore architecture.
* Automation depends on CloudWatch alarm evaluation.
* Human investigation is required for unsupported or unresolved incidents.

---

# 22. Future Improvements

Potential future production enhancements include:

```text
Current V2.0
     ↓
Multi-AZ
     ↓
Load Balancing
     ↓
Auto Scaling
     ↓
Automated Instance Replacement
     ↓
Centralized Backup / Restore
     ↓
Additional Incident Types
     ↓
Expanded Diagnostics
     ↓
Infrastructure as Code
```

These are **future possibilities** and are not implemented components of the current V2.0 architecture.

---

# 23. HLD Summary

```text
                    CLOUDOPS NOC V2.0

                          EC2
                     HTTPD Workload
                          │
                ┌─────────┴─────────┐
                │                   │
          P1 Monitoring        P2 Monitoring
                │                   │
        CloudWatch Agent       CPUUtilization
                │                   │
       procstat PID Count            │
                │                   │
                ▼                   ▼
       NOC-cloudops-automate      cpu alert
                │                   │
                └─────────┬─────────┘
                          │
                  CloudWatch Alarm
                          │
                   Direct Event
                          │
                          ▼
                        Lambda
                          │
                    Alarm Parsing
                          │
                 Actionable Alarm Gate
                          │
                 ┌────────┴────────┐
                 │                 │
                P1                P2
                 │                 │
            Remediation        Diagnosis
                 │                 │
                 └────────┬────────┘
                          │
                         SSM
                          │
                     SSM Agent
                          │
                         EC2
                          │
                       Result
                          │
                         SNS
                          │
                  CloudOps Engineer
```

---

# 24. Conclusion

The **CloudOps NOC Automation V2.0 High-Level Design** demonstrates an AWS-native, event-driven approach to controlled incident management.

The design separates the operational workflow into:

> **Detect → Classify → Decide → Act → Verify → Recover / Escalate**

P1 HTTPD incidents use:

```text
CloudWatch
→ Lambda
→ Systems Manager
→ EC2
→ Verification
→ SNS
```

P2 CPU incidents use:

```text
CloudWatch
→ Lambda
→ Systems Manager
→ Diagnosis
→ SNS
→ Manual Review
```

The architecture demonstrates that effective CloudOps automation is not about automatically remediating every alarm.

Instead, automation should identify the incident, determine whether an action is safe and appropriate, execute controlled operations, verify the result, and escalate to a human operator when necessary.
