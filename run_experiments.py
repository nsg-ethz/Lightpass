import subprocess


def run_shell_command(command: str) -> subprocess.CompletedProcess[bytes]:
    """Run a shell command, displaying its output and raising on failure."""
    return subprocess.run(
        command,
        shell=True,
        check=True,
    )

#run_shell_command("sudo apt install python3-venv")

print(run_shell_command("pip install -r requirements.txt"))

print("Create Testcases, this can take around one hour")
#print(run_shell_command("cd netbench && python3 create_testcases.py"))

print("Compile Netbench")
print(run_shell_command("cd netbench && mvn clean compile assembly:single"))

print("Run all netbench experiments")
print(run_shell_command("cd netbench && python3 testrunner.py"))


print(run_shell_command("cd algo && python3 algo.py"))