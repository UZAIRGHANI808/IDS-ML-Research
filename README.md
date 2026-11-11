# Experimental intrusion detection dashboard

This project trains a binary classifier on NSL-KDD and displays experimental live network connection predictions. It is a research demonstration, not a validated security product. A predicted attack is not a confirmed incident; the model does not identify novel attack types.

## Setup and run (Windows)

Install Python, [Npcap](https://npcap.com/) and the packages in `requirements.txt`. Npcap installation and capture may require Windows administrator permissions.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe train_live_model.py
```

Run these commands in separate terminals in the project directory:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run
```

```powershell
.\.venv\Scripts\python.exe real_time_ids_advance.py
```

Open http://127.0.0.1:5000/. The dashboard refreshes every 10 seconds. Press Ctrl+C in each terminal to stop. The collector saves time, protocol, byte counts, duration and prediction in `live_events.sqlite3`; it does not save IP addresses or payloads. Its counts persist across restarts.

## Model and evaluation

The training script reads `datasets/KDDTrain+.txt` and `datasets/nsl kddest.txt`. The latter is the NSL-KDD `KDDTest+.txt` file, retained under the original project's filename. The dataset is available from the [Canadian Institute for Cybersecurity](https://www.unb.ca/cic/datasets/nsl.html); cite NSL-KDD and the paper referenced there if using or redistributing it.

The script compares unweighted and balanced random forests using attack F1 on a stratified validation split of training data. It retrains the chosen model on the complete training set, evaluates once on the separate test set, and writes `model_report.json` and `live_model.pkl`. The dashboard displays binary accuracy, attack recall and the normal-traffic false positive rate. Detailed precision, F1 and confusion counts are in the report. These figures concern NSL-KDD, not live traffic. Rare attack categories and generalization to real networks need separate evaluation; no minimum accuracy is guaranteed.

## Important limitations

Live traffic is grouped approximately by protocol and endpoint pairs, with a 10-second idle timeout and 60-second maximum interval. Duration and transport payload byte counts are only approximations of the corresponding NSL-KDD connection features: direction is inferred from the first packet observed, captures may start mid-connection, retransmissions can be counted, and long connections may be split. Only duration, protocol, and directional byte counts are used. The historic training dataset differs substantially from live traffic, and no labelled live dataset has been used to validate these predictions. Live traffic may be missed if the wrong interface is selected or capture permissions are insufficient. Results cannot establish the presence or absence of an intrusion.

The original `main.py` and multiclass model scripts remain for the offline project pipeline. Their output in `attack_alerts.csv` is separate from live events and is not used by the dashboard.
