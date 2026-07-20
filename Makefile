# Convenience targets. All commands run from the repository root.
.PHONY: install test collect clean-data analyze assets validate pipeline

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v

collect:
	python -m src.data_collection

clean-data:
	python -m src.data_cleaning
	python -m src.data_validation

analyze:
	python -m src.run_analysis

assets:
	python -m src.generate_report_assets

validate:
	python -m src.validate_publication

pipeline:
	python run_pipeline.py
