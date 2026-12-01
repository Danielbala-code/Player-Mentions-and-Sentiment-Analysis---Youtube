"""Run the frozen experiment after real human labels have been saved."""
import json
import pandas as pd
from core import ROOT,csv_bytes
from reporting import read_json
from stance_model import attach_labels,run_experiment,validate_sample_manifest


def save_experiment(data):
    validate_sample_manifest(data,read_json(ROOT/'outputs/stance_sample_manifest.json',{}))
    report,predictions,coefficients=run_experiment(data)
    folder=ROOT/'outputs'/('stance_'+report['fingerprint'][:12]);folder.mkdir(exist_ok=True)
    (folder/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (folder/'test_predictions.csv').write_bytes(csv_bytes(predictions))
    (folder/'feature_weights.csv').write_bytes(csv_bytes(coefficients))
    (ROOT/'outputs/latest_stance.json').write_text(json.dumps({'path':str(folder)}),encoding='utf-8')
    return report,predictions,coefficients


if __name__=='__main__':
    sample=pd.read_csv(ROOT/'data/stance_sample.csv',keep_default_na=False)
    data=attach_labels(sample,read_json(ROOT/'reviews/stance.json',{}))
    report,_,_=save_experiment(data)
    print(json.dumps(report,indent=2))
