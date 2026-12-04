
from teamflow.models.task import TaskStatus
from teamflow.services.task_service import TaskService


def run_cli(service: TaskService) -> None:

    while True:
        print("\n========== TEAMFLOW ==========")
        print("1. Create Task")
        print("2. View All Tasks")
        print("3. Update Task Title")
        print("4. Update Task Status")
        print("5. Delete Task")
        print("6. Exit")
        print("==============================")

        choice = input("Enter your choice: ").strip()

        try:

            if choice == "1":
                title = input("Enter task title: ")
                description = input("Enter description: ")
                workspace_id = int(input("Enter workspace ID: "))
                created_by = int(input("Enter creator ID: "))

                task = service.create_task(
                    title,
                    description,
                    workspace_id,
                    created_by
                )

                print(f"Task created successfully! ID: {task.task_id}")

            elif choice == "2":
                tasks = service.get_all_tasks()

                if not tasks:
                    print("No tasks found.")
                    continue

                for task in tasks:
                    print("\n--------------------")
                    print(f"ID: {task.task_id}")
                    print(f"Title: {task.title}")
                    print(f"Description: {task.description}")
                    print(f"Status: {task.status.value}")
                    print(f"Workspace: {task.workspace_id}")
                    print(f"Created by: {task.created_by}")
                    print(f"Assignee: {task.assignee_id}")
                    print(f"Due date: {task.due_date}")

            elif choice == "3":
                task_id = int(input("Enter task ID: "))
                new_title = input("Enter new title: ")

                updated = service.update_task_title(
                    task_id,
                    new_title
                )

                if updated:
                    print("Task title updated successfully.")
                else:
                    print("Task not found.")

            elif choice == "4":
                task_id = int(input("Enter task ID: "))
                print("Available statuses: pending, in_progress, completed")

                status_value = input("Enter new status: ").strip()

                new_status = TaskStatus(status_value)

                updated = service.update_task_status(
                    task_id,
                    new_status
                )

                if updated:
                    print("Task status updated successfully.")
                else:
                    print("Task not found.")

            elif choice == "5":
                task_id = int(input("Enter task ID: "))

                deleted = service.delete_task(task_id)

                if deleted:
                    print("Task deleted successfully.")
                else:
                    print("Task not found.")

            elif choice == "6":
                print("Thank you for using TeamFlow!")
                break

            else:
                print("Invalid choice. Please select 1-6.")

        except ValueError as error:
            print(f"Invalid input: {error}")
