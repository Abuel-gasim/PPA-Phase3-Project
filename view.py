from datetime import datetime
from controllers import (
    AuthController,
    DashboardController,
    EventController,
    FinanceController,
    GoalController,
    ScheduleController,
)


class ConsoleView:
    """MVC View: handles terminal menus, user inputs, and delete confirmations (NFR4)."""

    def __init__(
        self,
        auth_ctrl: AuthController,
        schedule_ctrl: ScheduleController,
        goal_ctrl: GoalController,
        event_ctrl: EventController,
        finance_ctrl: FinanceController,
        dashboard_ctrl: DashboardController,
    ):
        self._auth = auth_ctrl
        self._schedule = schedule_ctrl
        self._goals = goal_ctrl
        self._events = event_ctrl
        self._finance = finance_ctrl
        self._dashboard = dashboard_ctrl

    @staticmethod
    def _confirm_delete(label: str) -> bool:
        return input(f"Are you sure you want to delete {label}? (y/n): ").strip().lower() == "y"

    def run(self) -> None:
        while True:
            if self._auth.current_user is None:
                if not self._auth_menu():
                    break
            else:
                self._main_menu()

    def _auth_menu(self) -> bool:
        print("\n" + "=" * 48)
        print("  PERSONAL ASSISTANT APPLICATION (PAA)")
        print("=" * 48)
        print("1. Register New Account")
        print("2. Login")
        print("0. Exit")
        ch = input("Choose: ").strip()

        if ch == "1":
            name = input("Full Name: ")
            email = input("Email: ")
            pw = input("Password (min 8 chars): ")
            _, msg = self._auth.register(name, email, pw)
            print(">>", msg)
        elif ch == "2":
            email = input("Email: ")
            pw = input("Password: ")
            ok, msg = self._auth.login(email, pw)
            print(">>", msg)
            if ok:
                self._show_dashboard()
        elif ch == "0":
            print("Goodbye!")
            return False
        else:
            print(">> Invalid choice.")
        return True

    def _main_menu(self) -> None:
        user = self._auth.current_user
        print("\n" + "=" * 48)
        print(f"  MAIN MENU | User: {user.full_name}")
        print("=" * 48)
        print("1. Personal Dashboard & Filters (FR6)")
        print("2. Appointments & Tasks (FR2)")
        print("3. Personal Goals (FR3)")
        print("4. Events & Reminders (FR4)")
        print("5. Budget & Expenses in EGP (FR5)")
        print("6. Account & Profile Settings (FR1)")
        print("0. Logout")
        ch = input("Choose: ").strip()

        if ch == "1":
            self._dashboard_menu()
        elif ch == "2":
            self._schedule_menu()
        elif ch == "3":
            self._goals_menu()
        elif ch == "4":
            self._events_menu()
        elif ch == "5":
            self._finance_menu()
        elif ch == "6":
            self._profile_menu()
        elif ch == "0":
            self._auth.logout()
            print(">> Logged out.")
        else:
            print(">> Invalid choice.")

    # --- Dashboard (FR6) ---
    def _dashboard_menu(self) -> None:
        self._show_dashboard()
        if input("\nApply filter? (y/n): ").strip().lower() == "y":
            print("Periods: All | Today | This Week | This Month")
            period = input("Period (blank for All): ").strip() or "All"
            category = input("Budget Category (blank for All): ").strip()
            self._show_dashboard(period, category)

    def _show_dashboard(self, period: str = "All", category: str = "") -> None:
        user = self._auth.current_user
        s = self._dashboard.load_dashboard(user.user_id, period, category)
        print("\n" + "-" * 48)
        print(f"  DASHBOARD [Period: {s['filter_period']} | Category: {s['filter_category']}]")
        print("-" * 48)

        print("Upcoming Appointments:")
        for a in s["upcoming_appointments"]:
            print("  -", a.get_details())
        if not s["upcoming_appointments"]:
            print("  (None)")

        print("Pending / Overdue Tasks:")
        for t in s["pending_tasks"]:
            print("  -", t.get_details())
        if not s["pending_tasks"]:
            print("  (None)")

        print("Active Goals:")
        for g in s["active_goals"]:
            print("  -", g.get_details())
        if not s["active_goals"]:
            print("  (None)")

        print("Upcoming Events:")
        for ev in s["upcoming_events"]:
            print("  -", ev.get_details())
        if not s["upcoming_events"]:
            print("  (None)")

        print(f"Budget Status (Total Expenses: {s['total_expenses']:.2f} EGP):")
        for b in s["budgets"]:
            print(
                f"  - {b['category']} ({b['period']}): {b['spent']:.2f}/{b['limit']:.2f} EGP "
                f"| Remaining: {b['remaining']:.2f} EGP | Status: {b['status']}"
            )
        if not s["budgets"]:
            print("  (No budgets set)")

    # --- Appointments & Tasks (FR2) ---
    def _schedule_menu(self) -> None:
        user = self._auth.current_user
        while True:
            print("\n--- Appointments & Tasks ---")
            print("1. View All (Appointments & Tasks)")
            print("2. Add Appointment")
            print("3. Cancel / Delete Appointment")
            print("4. Add Task")
            print("5. Update Task Status")
            print("6. Delete Task")
            print("0. Back")
            ch = input("Choose: ").strip()

            if ch == "1":
                # Polymorphism: both Appointment and Task inherit ScheduleItem and implement get_details()
                items = (
                    self._schedule.get_user_appointments(user.user_id)
                    + self._schedule.get_user_tasks(user.user_id)
                )
                if not items:
                    print(">> No appointments or tasks yet.")
                for item in items:
                    print(" ", item.get_details())
            elif ch == "2":
                title = input("Title: ")
                desc = input("Description (optional): ")
                date = input("Date (YYYY-MM-DD): ")
                start = input("Start Time (HH:MM): ")
                end = input("End Time (HH:MM): ")
                loc = input("Location (optional): ")
                ok, msg, _ = self._schedule.create_appointment(user, title, desc, date, start, end, loc)
                print(">>", msg)
                if not ok and "Schedule Conflict" in msg:
                    if input("Save anyway? (y/n): ").strip().lower() == "y":
                        _, msg2, _ = self._schedule.create_appointment(
                            user, title, desc, date, start, end, loc, force_save=True
                        )
                        print(">>", msg2)
            elif ch == "3":
                try:
                    aid = int(input("Appointment ID: "))
                except ValueError:
                    print(">> Invalid ID.")
                    continue
                act = input("Type 'c' to Cancel or 'd' to Delete: ").strip().lower()
                if act == "c":
                    print(">>", self._schedule.cancel_appointment(user.user_id, aid)[1])
                elif act == "d" and self._confirm_delete(f"Appointment #{aid}"):
                    print(">>", self._schedule.delete_appointment(user.user_id, aid)[1])
            elif ch == "4":
                title = input("Task Title: ")
                desc = input("Description (optional): ")
                due = input("Due Date (YYYY-MM-DD): ")
                prio = input("Priority (Low / Medium / High): ").strip() or "Medium"
                _, msg, task = self._schedule.create_task(user.user_id, title, desc, due, prio)
                print(">>", msg)
                if task and task.status == "Overdue":
                    print(">> Due date passed: task automatically marked as Overdue.")
            elif ch == "5":
                try:
                    tid = int(input("Task ID: "))
                except ValueError:
                    print(">> Invalid ID.")
                    continue
                st = input("New Status (To-Do / In Progress / Done): ").strip()
                print(">>", self._schedule.update_task_status(user.user_id, tid, st)[1])
            elif ch == "6":
                try:
                    tid = int(input("Task ID: "))
                except ValueError:
                    print(">> Invalid ID.")
                    continue
                if self._confirm_delete(f"Task #{tid}"):
                    print(">>", self._schedule.delete_task(user.user_id, tid)[1])
            elif ch == "0":
                break

    # --- Personal Goals (FR3) ---
    def _goals_menu(self) -> None:
        user = self._auth.current_user
        while True:
            print("\n--- Personal Goals ---")
            print("1. View Goals")
            print("2. Create Goal")
            print("3. Update Progress (0-100%)")
            print("4. Delete Goal")
            print("0. Back")
            ch = input("Choose: ").strip()

            if ch == "1":
                goals = self._goals.get_user_goals(user.user_id)
                for g in goals:
                    print(" ", g.get_details())
                if not goals:
                    print(">> No goals yet.")
            elif ch == "2":
                title = input("Goal Title: ")
                date = input("Target Date (YYYY-MM-DD): ")
                print(">>", self._goals.create_goal(user.user_id, title, date)[1])
            elif ch == "3":
                try:
                    gid = int(input("Goal ID: "))
                    pct = int(input("New Progress (0-100): "))
                except ValueError:
                    print(">> Enter valid numbers.")
                    continue
                print(">>", self._goals.update_goal_progress(user.user_id, gid, pct)[1])
            elif ch == "4":
                try:
                    gid = int(input("Goal ID: "))
                except ValueError:
                    print(">> Invalid ID.")
                    continue
                if self._confirm_delete(f"Goal #{gid}"):
                    print(">>", self._goals.delete_goal(user.user_id, gid)[1])
            elif ch == "0":
                break

    # --- Events (FR4) ---
    def _events_menu(self) -> None:
        user = self._auth.current_user
        while True:
            print("\n--- Events & Reminders ---")
            print("1. View Events")
            print("2. Add Event")
            print("3. Delete Event")
            print("0. Back")
            ch = input("Choose: ").strip()

            if ch == "1":
                events = self._events.get_user_events(user.user_id)
                for ev in events:
                    print(" ", ev.get_details())
                if not events:
                    print(">> No events yet.")
            elif ch == "2":
                title = input("Event Title: ")
                etype = input("Type (Birthday, Meeting, etc.): ")
                edate = input("Date (YYYY-MM-DD): ")
                etime = input("Time (HH:MM): ")
                rem = input("Enable Reminder? (y/n): ").strip().lower() == "y"
                rtime = input("Reminder Time (e.g., 1 hour before): ") if rem else ""
                print(">>", self._events.create_event(user.user_id, title, etype, edate, etime, rem, rtime)[1])
            elif ch == "3":
                try:
                    eid = int(input("Event ID: "))
                except ValueError:
                    print(">> Invalid ID.")
                    continue
                if self._confirm_delete(f"Event #{eid}"):
                    print(">>", self._events.delete_event(user.user_id, eid)[1])
            elif ch == "0":
                break

    # --- Budget & Expenses (FR5) ---
    def _finance_menu(self) -> None:
        user = self._auth.current_user
        while True:
            print("\n--- Budget & Expenses (EGP) ---")
            print("1. View Budgets & Expenses")
            print("2. Set Budget")
            print("3. Record Expense")
            print("4. Delete Expense")
            print("0. Back")
            ch = input("Choose: ").strip()

            if ch == "1":
                budgets = self._finance.get_user_budgets(user.user_id)
                expenses = self._finance.get_user_expenses(user.user_id)
                print("Budgets:")
                for b in budgets:
                    spent = b.calculate_total_spent(expenses)
                    rem = b.get_remaining_budget(expenses)
                    print(
                        f"  [Budget #{b.budget_id}] {b.category} ({b.period}): "
                        f"Limit {b.limit_amount:.2f} | Spent {spent:.2f} | Remaining {rem:.2f} EGP "
                        f"| Status: {b.check_threshold(expenses)}"
                    )
                if not budgets:
                    print("  (None)")
                print("Expenses:")
                for e in expenses:
                    print(" ", e.get_details())
                if not expenses:
                    print("  (None)")
            elif ch == "2":
                cat = input("Category (e.g., Food): ")
                period = input("Period (e.g., Monthly): ") or "Monthly"
                try:
                    limit = float(input("Limit (EGP): "))
                    t_raw = input("Alert Threshold % (Enter for 80): ").strip()
                    thresh = float(t_raw) if t_raw else 80.0
                except ValueError:
                    print(">> Invalid number.")
                    continue
                print(">>", self._finance.set_budget(user.user_id, cat, period, limit, thresh)[1])
            elif ch == "3":
                try:
                    amt = float(input("Amount (EGP): "))
                except ValueError:
                    print(">> Invalid amount.")
                    continue
                cat = input("Category: ")
                today = datetime.now().strftime("%Y-%m-%d")
                date = input(f"Date (YYYY-MM-DD, Enter for {today}): ").strip() or today
                note = input("Note (optional): ")
                ok, msg, summary = self._finance.add_expense(user, amt, cat, date, note)
                print(">>", msg)
                if ok and summary.get("alert_message"):
                    print(">> !!!", summary["alert_message"])
            elif ch == "4":
                try:
                    ex_id = int(input("Expense ID: "))
                except ValueError:
                    print(">> Invalid ID.")
                    continue
                if self._confirm_delete(f"Expense #{ex_id}"):
                    print(">>", self._finance.delete_expense(user.user_id, ex_id)[1])
            elif ch == "0":
                break

    # --- Profile (FR1) ---
    def _profile_menu(self) -> None:
        user = self._auth.current_user
        print(f"\n--- Profile ---\nName : {user.full_name}\nEmail: {user.email}")
        print("1. Update Profile\n2. Change Password\n0. Back")
        ch = input("Choose: ").strip()
        if ch == "1":
            print(">>", self._auth.update_profile(input("New Name: "), input("New Email: "))[1])
        elif ch == "2":
            print(">>", self._auth.change_password(input("Old Password: "), input("New Password (min 8): "))[1])
