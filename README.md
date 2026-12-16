# Personal Assistant Application (PAA) – Phase 3

**Github Repo Link:** https://github.com/Abuel-gasim/PPA-Phase3-Project       
**Course:** Software Engineering (Fall 2026) – Cairo University, FCAI  
**Teaching Assistant:** Eng. Randa  

## Team Members
| # | Student Name | Student ID |
|---|--------------|------------|
| 1 | Abuelgasim Anas Abuelgasim | 20230704 |
| 2 | Sufyan Ali Hussein | 20230796 |
| 3 | Abdelelah Ahmed Mohamed Ahmed | 20230826 |
| 4 | Abdulrahman Saeed Araby | 20240304 |
| 5 | Abdelrahman Ahmed Abdelrahman Abdalla | 20210867 |

---

## Refined Design (SOLID Principles)
Compared to our Phase 2 Class Diagram (Section 11), we refined the design to apply SOLID principles:

```mermaid
classDiagram
    class IStorage {
        <<interface>>
        +load_all() dict
        +save_all(data) void
    }
    class JsonStorage {
        -filepath: str
        +load_all() dict
        +save_all(data) void
    }
    IStorage <|.. JsonStorage

    class INotifier {
        <<interface>>
        +notify(message) void
    }
    class ConsoleNotifier {
        +notify(message) void
    }
    INotifier <|.. ConsoleNotifier

    class User {
        -user_id: int
        -name: str
        -email: str
        -password_hash: str
        -failed_attempts: int
        -is_locked: bool
        +verify_password(raw) bool
    }

    class ScheduleItem {
        <<abstract>>
        #item_id: int
        #title: str
        #description: str
        +display_summary()* str
    }
    class Appointment {
        -date: str
        -start_time: str
        -end_time: str
        -location: str
        +overlaps_with(other) bool
        +display_summary() str
    }
    class Task {
        -due_date: str
        -priority: str
        -status: str
        +display_summary() str
    }
    ScheduleItem <|-- Appointment
    ScheduleItem <|-- Task

    class Goal {
        -goal_id: int
        -title: str
        -target_date: str
        -progress: int
        -status: str
        +update_progress(pct) void
    }
    class Event {
        -event_id: int
        -title: str
        -event_type: str
        -date: str
        -time: str
        -reminder: str
    }
    class Budget {
        -category: str
        -period: str
        -limit: float
        -threshold_pct: float
    }
    class Expense {
        -expense_id: int
        -amount: float
        -category: str
        -date: str
        -note: str
    }

    class Controllers
    class ConsoleView

    ConsoleView --> Controllers
    Controllers --> IStorage
    Controllers --> INotifier
    Controllers --> User
    Controllers --> ScheduleItem
    Controllers --> Goal
    Controllers --> Event
    Controllers --> Budget
    Controllers --> Expense
```

---

## Manual Testing Checklist

| Test Case | Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- |
| **MT-01** | Register & Login (`FR1`) | Account created; dashboard loads after valid login | Pass |
| **MT-02** | 5 Failed Logins (`FR1`) | Account locked after 5 consecutive wrong passwords | Pass |
| **MT-03** | Appointment Overlap (`FR2`) | Schedule conflict warning displayed before saving | Pass |
| **MT-04** | Past-Due Task (`FR2`) | Task automatically marked as `Overdue` | Pass |
| **MT-05** | Goal Progress (`FR3`) | Status updates to `Active` (50%) then `Completed` (100%) | Pass |
| **MT-06** | Event Reminder (`FR4`) | Event saved with scheduled reminder notification | Pass |
| **MT-07** | Budget Alerts (`FR5`) | Warning at >=80% and exceeded alert at >100% | Pass |
| **MT-08** | Dashboard Filter (`FR6`) | Summary filtered accurately by period and category | Pass |
| **MT-09** | Delete Confirmation (`NFR4`) | Prompt asks `(y/n)` before deleting any record | Pass |
