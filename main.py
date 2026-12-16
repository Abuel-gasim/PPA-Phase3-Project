from storage import JsonStorage
from models import NotificationService
from controllers import (
    AuthController,
    DashboardController,
    EventController,
    FinanceController,
    GoalController,
    ScheduleController,
)
from view import ConsoleView


def main():
    # Dependency Injection (SOLID: Dependency Inversion Principle)
    storage = JsonStorage("paa_data.json")
    notifier = NotificationService()

    auth_ctrl = AuthController(storage)
    schedule_ctrl = ScheduleController(storage, notifier)
    goal_ctrl = GoalController(storage)
    event_ctrl = EventController(storage, notifier)
    finance_ctrl = FinanceController(storage, notifier)
    dashboard_ctrl = DashboardController(schedule_ctrl, goal_ctrl, event_ctrl, finance_ctrl)

    app_view = ConsoleView(
        auth_ctrl, schedule_ctrl, goal_ctrl, event_ctrl, finance_ctrl, dashboard_ctrl
    )
    app_view.run()


if __name__ == "__main__":
    main()
