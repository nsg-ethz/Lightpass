import argparse
import subprocess


def run_shell_command(command: str) -> subprocess.CompletedProcess[bytes]:
    """Run a shell command, displaying its output and raising on failure."""
    return subprocess.run(
        command,
        shell=True,
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run selected Lightpass experiment setup and execution steps."
    )
    parser.add_argument(
        "--install_requirements",
        action="store_true",
        help="Install Python requirements.",
    )
    parser.add_argument(
        "--create_experiment_files",
        action="store_true",
        help="Create NetBench experiment files.",
    )
    parser.add_argument(
        "--compile_netbench",
        action="store_true",
        help="Compile NetBench.",
    )
    parser.add_argument(
        "--run_netbench",
        action="store_true",
        help="Run NetBench experiments.",
    )
    parser.add_argument(
        "--run_algo",
        action="store_true",
        help="Run the algorithm experiments.",
    )
    parser.add_argument(
            "--lightweight",
            action="store_true",
            help="Run the full lightweight experiment",
    )

    args = parser.parse_args()

    selected_steps = (
        args.install_requirements
        or args.create_experiment_files
        or args.compile_netbench
        or args.run_netbench
        or args.run_algo
    )

    if not selected_steps or args.install_requirements:
        print(run_shell_command("pip install -r requirements.txt"))


    if not selected_steps or args.create_experiment_files:
        print("Create Testcases, this can take up to one hour")
        if args.lightweight:
            print(run_shell_command("cd netbench && python3 create_testcases.py --lightweight"))
        else:
            print(run_shell_command("cd netbench && python3 create_testcases.py"))
    
    if not selected_steps or args.compile_netbench:
        print("Compile Netbench")
        print(run_shell_command("cd netbench && mvn clean compile assembly:single"))

    
    if not selected_steps or args.run_netbench:
        print("Run the Experiments, this can take multiple Days")
        if args.lightweight:
            print(run_shell_command("cd netbench && python3 testrunner.py --lightweight"))
        else:
            print(run_shell_command("cd netbench && python3 testrunner.py"))

    if not selected_steps or args.run_algo:
        print(run_shell_command("cd algo && python3 algo.py"))


if __name__ == "__main__":
    main()
