"""Train and evaluate a binary model using only approximate live-available fields."""
import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

BASE = Path(__file__).resolve().parent
COLUMNS = ['duration', 'protocol_type', 'service', 'flag', 'src_bytes', 'dst_bytes', 'land', 'wrong_fragment', 'urgent', 'hot', 'num_failed_logins', 'logged_in', 'num_compromised', 'root_shell', 'su_attempted', 'num_root', 'num_file_creations', 'num_shells', 'num_access_files', 'num_outbound_cmds', 'is_host_login', 'is_guest_login', 'count', 'srv_count', 'serror_rate', 'srv_serror_rate', 'rerror_rate', 'srv_rerror_rate', 'same_srv_rate', 'diff_srv_rate', 'srv_diff_host_rate', 'dst_host_count', 'dst_host_srv_count', 'dst_host_same_srv_rate', 'dst_host_diff_srv_rate', 'dst_host_same_src_port_rate', 'dst_host_srv_diff_host_rate', 'dst_host_serror_rate', 'dst_host_srv_serror_rate', 'dst_host_rerror_rate', 'dst_host_srv_rerror_rate', 'label', 'difficulty_level']
FEATURES = ['duration', 'protocol_type', 'src_bytes', 'dst_bytes']

def load(path):
    data = pd.read_csv(path, names=COLUMNS, header=None)
    return data[FEATURES], (data.label != 'normal').astype(int)

def make_model(weight):
    prep = ColumnTransformer([('protocol', OneHotEncoder(handle_unknown='ignore'), ['protocol_type'])], remainder='passthrough')
    return make_pipeline(prep, RandomForestClassifier(n_estimators=100, min_samples_leaf=3, n_jobs=1, random_state=42, class_weight=weight))

def metrics(y, predicted):
    tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    return {'accuracy': accuracy_score(y, predicted), 'attack_precision': precision_score(y, predicted, zero_division=0), 'attack_recall': recall_score(y, predicted, zero_division=0), 'attack_f1': f1_score(y, predicted, zero_division=0), 'false_positive_rate': float(fp / (fp + tn)) if fp + tn else 0.0, 'confusion_matrix': {'tn': int(tn), 'fp': int(fp), 'fn': int(fn), 'tp': int(tp)}}

def main():
    x, y = load(BASE / 'datasets' / 'KDDTrain+.txt')
    x_train, x_val, y_train, y_val = train_test_split(x, y, stratify=y, test_size=.2, random_state=42)
    candidates = []
    for name, weight in [('unweighted', None), ('balanced', 'balanced')]:
        print('Training', name, flush=True)
        model = make_model(weight)
        model.fit(x_train, y_train)
        result = metrics(y_val, model.predict(x_val))
        candidates.append((name, weight, result))
        print(name, result, flush=True)
    name, weight, _ = max(candidates, key=lambda item: item[2]['attack_f1'])
    model = make_model(weight)
    model.fit(x, y)
    x_test, y_test = load(BASE / 'datasets' / 'nsl kddest.txt')
    report = {'features': FEATURES, 'selection': 'Highest attack F1 on stratified 20% training validation split', 'selected': name, 'validation': {item[0]: item[2] for item in candidates}, 'test': metrics(y_test, model.predict(x_test))}
    joblib.dump(model, BASE / 'live_model.pkl')
    (BASE / 'model_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Test:', report['test'], flush=True)

if __name__ == '__main__':
    main()
