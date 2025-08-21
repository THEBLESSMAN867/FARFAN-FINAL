"""
Setup script for the Multi-Criteria Analysis Dashboard.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="multi-criteria-dashboard",
    version="0.1.0",
    author="Dashboard Team",
    description="A comprehensive dashboard for multi-criteria analysis with Plotly Dash",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "dash>=2.14.1",
        "plotly>=5.17.0",
        "pandas>=2.0.3",
        "sqlalchemy>=2.0.21",
        "dash-bootstrap-components>=1.5.0",
        "dash-extensions>=1.0.4",
        "python-dotenv>=1.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
            "black>=23.0",
            "flake8>=6.0",
            "mypy>=1.0",
        ],
        "export": [
            "openpyxl>=3.1.0",
            "kaleido>=0.2.1",  # For Plotly image export
        ],
    },
    entry_points={
        "console_scripts": [
            "run-dashboard=dashboard.app:app.run_server",
        ],
    },
)