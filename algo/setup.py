from setuptools import setup
from Cython.Build import cythonize

setup(name="fast_matching", ext_modules=cythonize('fast_matching.pyx'),)
