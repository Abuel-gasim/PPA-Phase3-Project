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

## Project Overview
implemented in Python using the MVC architecture to manage accounts, appointments, tasks, personal goals, events, budgets, and expenses.

## Design Refinements (SOLID)
- **Single Responsibility:** Separated data models, JSON storage, business logic, and console UI into distinct modules.
- **Open/Closed & Liskov Substitution:** Used a base `ScheduleItem` class extended by `Appointment` and `Task`.
- **Dependency Inversion:** Controllers depend on storage and notification abstractions rather than hardcoded implementations.
