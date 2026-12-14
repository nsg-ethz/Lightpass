import os
import sys
from subprocess import call


# Check collection run folder path given as first argument
coll_run_folder_path = sys.argv[1]

# Name all the direct sub-folders
sub_folders = [name for name in os.listdir(coll_run_folder_path) if os.path.isdir(os.path.join(coll_run_folder_path, name))]

# Call the analysis on each of the sub-folders (which are run folders)
i=1
for f in sub_folders:
    run_folder_path = coll_run_folder_path + "/" + f
    print(str(i) + "/" + str(len(sub_folders)) + "..." + run_folder_path)
    call(["python", "multi_analyze.py", run_folder_path])
    i = i + 1

    sub_folders2 = [name for name in os.listdir(run_folder_path) if os.path.isdir(os.path.join(run_folder_path, name))]
    j=1
    for f2 in sub_folders2:
        run_folder_path2 = run_folder_path + "/" + f2
        print(str(j) + "/" + str(len(sub_folders)) + "..." + run_folder_path2)
        call(["python", "multi_analyze.py", run_folder_path2])
        j = j + 1