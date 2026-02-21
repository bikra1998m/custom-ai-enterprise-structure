#!/bin/bash

echo "Cleaning up Custom AI Python service..."

find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
find . -type f -name "*.pyc" -delete 2>/dev/null
find . -type f -name "*.pyo" -delete 2>/dev/null

rm -rf .pytest_cache
rm -rf htmlcov
rm -f .coverage
rm -f coverage.xml

rm -rf build
rm -rf dist
rm -rf *.egg-info

# rm -rf logs/*.log

echo "Cleanup complete!"