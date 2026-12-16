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
    class JsonStorage
    IStorage <|.. JsonStorage

    class INotifier {
        <<interface>>
        +schedule_reminder(event) str
        +send_alert(user, msg) str
    }
    class NotificationService
    INotifier <|.. NotificationService

    class ScheduleItem {
        <<abstract>>
        +validate()* bool
        +get_details()* str
        +to_dict()* dict
    }
    class Appointment
    class Task
    ScheduleItem <|-- Appointment
    ScheduleItem <|-- Task

    class ConsoleView
    class Controllers
    ConsoleView --> Controllers
    Controllers --> IStorage
    Controllers --> INotifier
    Controllers --> ScheduleItem
'''

---

## Manual Testing Checklist
| Test | Feature Tested | Expected Result | Status |
|------|---------------|-----------------|--------|
| MT1 | Register, login & 5 wrong passwords (FR1) | Password hashed in JSON; account locks after 5th failed attempt | PASS |
| MT2 | Overlapping appointments (FR2) | Displays `Schedule Conflict Warning` and asks to confirm or cancel | PASS |
| MT3 | Past-due task & combined schedule view (FR2) | Auto-marked `Overdue`; polymorphic list displays appointments & tasks | PASS |
| MT4 | Goal progress 0% → 50% → 100% (FR3) | Status transitions automatically: `NotStarted` → `Active` → `Completed` | PASS |
| MT5 | Event with reminder enabled (FR4) | Saves event and prints `[REMINDER SCHEDULED]` | PASS |
| MT6 | 1,000 EGP Food budget + 850 EGP expense (FR5) | Remaining `150.00 EGP` and immediate `BUDGET WARNING` (85%) | PASS |
| MT7 | Dashboard filter by period & category (FR6) | Displays matching appointments, tasks, goals, events, and budgets | PASS |
| MT8 | Cancel item deletion (NFR4) | Prompts `(y/n)` and keeps item intact on `n` | PASS |
