# Vidya Journal

[Open Vidya Journal](https://vidya-journal-production.up.railway.app/)

A Django study journal for third-semester Computer Engineering students at J.C. Bose University of Science and Technology, YMCA. Students can keep topic-wise notes, log study minutes, set weekly targets and review activity by day.

## Semester library

Study Material contains 41 readings with Hindi or English video lessons. PYQs contains 23 previous-year resources. Their catalogue and interface are included here. Viewing or downloading a PDF uses the live site when the file is absent locally.

## Run locally

On Windows, install Python and double-click START-VIDYA.cmd. Alternatively, run these commands from the project directory.

```sh
python -m pip install -r requirements.txt
python launch_vidya.py
```

Open the address printed by the launcher and choose **Open class demo** or create an account. Each installation starts with a separate database. Run the test suite with `python manage.py test`.

