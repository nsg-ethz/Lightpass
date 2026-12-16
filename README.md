# Lightpass

Hardware Requirements: 
- VM running Ubuntu 24.04
- 64 Cores
- 256 GB of RAM
- 200 GB of Storage

Software:
- Python 3.12 with pip + venv
- Maven (Apache Maven 3.8.7)
- Java (openjdk 21.0.13.1)

Run all experiment steps with `python3 run_experiments.py`. To run only selected steps,
pass one or more options: `--install_requirements`, `--create_testcases`,
`--compile_netbench`, `--run_netbench`, or `--run_algo`. 
For example, `python3 run_experiments.py --compile_netbench` compiles NetBench without running the
other steps. 
Run `python3 run_experiments.py --help` for details.





If you only want to run a subset of the experiments, you can comment out the experiments you don't want to run in `./netbench/testrunner.py`.
There you can also set the number of concurrent jobs that are allowed to run by setting `MAX_Screen`.
Make sure that you have enough memory, the Simulations start to consume more toward the end of the run.
We found a values of 20 should be fine to run with 256 GB of RAM.
