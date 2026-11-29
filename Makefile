.PHONY: all test compile run demo clean

all: compile test run

compile:
	python3 -m py_compile demo/*.py demo/agents/*.py demo/experiments/*.py trustswarm/*.py tests/*.py

test:
	python3 -m unittest discover -s tests -v

run:
	bash run_all.sh

demo:
	python3 demo/run_demo.py --all

clean:
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	find . -name '*.pyc' -delete