
from teamflow.models.task import TaskStatus
from teamflow.services.task_service import TaskService
from teamflow.exceptions import TaskNotFoundError, TeamFlowError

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

                service.update_task_title(task_id, new_title)
                print("Task title updated successfully.")

            elif choice == "4":
                task_id = int(input("Enter task ID: "))
                print("Available statuses: pending, in_progress, completed")

                status_value = input("Enter new status: ").strip()

                try:
                    new_status = TaskStatus(status_value)
                except ValueError:
                    print("Invalid status. Use: pending, in_progress, completed")
                    continue

                service.update_task_status(task_id, new_status)
                print("Task status updated successfully.")

            elif choice == "5":
                task_id = int(input("Enter task ID: "))

                service.delete_task(task_id)
                print("Task deleted successfully.")

            elif choice == "6":
                print("Thank you for using TeamFlow!")
                break

            else:
                print("Invalid choice. Please select 1-6.")

        except TaskNotFoundError:
            print("Task not found.")
        except (ValueError, TeamFlowError) as error:
            print(f"Invalid input: {error}")
