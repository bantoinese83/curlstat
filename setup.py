from setuptools import setup

setup(
    name="curlstat",
    version="1.0.0",
    py_modules=["curlstat"],
    entry_points={
        "console_scripts": [
            "curlstat=curlstat:main",
        ],
    },
    author="Monarch Labs",
    description="A beautiful curl timing visualizer for the terminal.",
    long_description=open("README.md").read() if hasattr(open("README.md"), "read") else "",
    long_description_content_type="text/markdown",
    python_requires=">=3.7",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
