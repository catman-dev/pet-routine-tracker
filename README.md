# Pet Routine Tracker

A simple Python CLI app to track care schedules for my pets (cats and dogs). It shows what tasks are due today, lets me mark tasks as done, and generates a weekly completion report.

## Features
- Add pets (cat/dog)
- Add tasks with recurrence rules: daily, weekly, every:N days
- View today's due tasks
- Mark tasks as done
- Weekly report (completion percentage)

## Requirements
- Python 3.x

## Run
python pet_tracker.py --help

## Example usage
python pet_tracker.py add-pet Bonita cat
python pet_tracker.py add-pet Moby dog

python pet_tracker.py add-task Bonita "Feed" daily
python pet_tracker.py add-task Bonita "Clean litter" daily
python pet_tracker.py add-task Bonita "Groom" weekly
python pet_tracker.py add-task Bonita "Deworm" every:90

python pet_tracker.py add-task Moby "Feed" daily
python pet_tracker.py add-task Moby "Walk" daily
python pet_tracker.py add-task Moby "Bath" weekly
python pet_tracker.py add-task Moby "Deworm" every:90

python pet_tracker.py today
python pet_tracker.py done Bonita "Feed"
python pet_tracker.py report week

## Notes
Data is stored locally in `data.json` (not committed to git).


