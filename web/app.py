import os
import sys
import json
from flask import Flask, render_template, request, jsonify, redirect, url_for

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.rule_checker import CiscoRuleChecker
from src.ai_engine import NetSageAIEngine
from src.review_system import HumanReviewSystem

app = Flask(__name__)
app.config['SECRET_KEY'] = 'netsage-ai-cisco-troubleshooter-2026'

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
CASES_JSON = os.path.join(DATA_DIR, 'cases.json')
RESPONSIBLE_AI_JSON = os.path.join(DATA_DIR, 'responsible_ai_cases.json')

rule_checker = CiscoRuleChecker()
ai_engine = NetSageAIEngine()
review_system = HumanReviewSystem()

def get_cases():
    if os.path.exists(CASES_JSON):
        with open(CASES_JSON, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def get_responsible_cases():
    if os.path.exists(RESPONSIBLE_AI_JSON):
        with open(RESPONSIBLE_AI_JSON, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

@app.route('/')
def studio():
    cases = get_cases()
    reviews = review_system.get_all_reviews()
    metrics = review_system.compute_agreement_metrics(total_cases=len(cases))
    return render_template('index.html', cases=cases, reviews=reviews, metrics=metrics)

@app.route('/cases')
def cases_view():
    cases = get_cases()
    reviews_map = {r['case_id']: r for r in review_system.get_all_reviews()}
    return render_template('cases.html', cases=cases, reviews_map=reviews_map)

@app.route('/reviews')
def reviews_view():
    cases = get_cases()
    reviews = review_system.get_all_reviews()
    reviews_map = {r['case_id']: r for r in reviews}
    metrics = review_system.compute_agreement_metrics(total_cases=len(cases))
    return render_template('reviews.html', cases=cases, reviews_map=reviews_map, metrics=metrics)

@app.route('/responsible-ai')
def responsible_ai_view():
    resp_cases = get_responsible_cases()
    return render_template('responsible_ai.html', resp_cases=resp_cases)

@app.route('/demo')
def demo_view():
    return render_template('demo.html')

@app.route('/analytics')
def analytics_view():
    cases = get_cases()
    concept_counts = {}
    osi_counts = {}
    for c in cases:
        concept = c.get('concept_tag', 'Other')
        concept_counts[concept] = concept_counts.get(concept, 0) + 1
        osi = c.get('osi_layer', 'Other')
        osi_counts[osi] = osi_counts.get(osi, 0) + 1
    return render_template('analytics.html', concept_counts=concept_counts, osi_counts=osi_counts)

# API Endpoints
@app.route('/api/cases')
def api_cases():
    return jsonify(get_cases())

@app.route('/api/diagnose', methods=['POST'])
def api_diagnose():
    data = request.json or {}
    symptom = data.get('symptom', '')
    topology = data.get('topology_note', '')
    show_outputs = data.get('show_outputs', '')
    case_id = data.get('case_id', 'CUSTOM-001')
    
    rule_findings = rule_checker.analyze(show_outputs, symptom, topology)
    ai_diagnosis = ai_engine.diagnose_case(case_id, symptom, topology, show_outputs, simulate_ai_error=False)
    
    return jsonify({
        'rule_findings': rule_findings,
        'ai_diagnosis': ai_diagnosis
    })

@app.route('/api/submit-review', methods=['POST'])
def api_submit_review():
    data = request.json or {}
    case_id = data.get('case_id')
    reviewer_name = data.get('reviewer_name', 'Senior Network Engineer')
    verdict = data.get('verdict', 'Accepted')
    original_root_cause = data.get('original_root_cause', '')
    corrected_root_cause = data.get('corrected_root_cause', '')
    original_fix = data.get('original_fix', '')
    corrected_fix = data.get('corrected_fix', '')
    rationale = data.get('correction_rationale', '')
    
    saved = review_system.save_review(
        case_id=case_id,
        reviewer_name=reviewer_name,
        verdict=verdict,
        original_root_cause=original_root_cause,
        corrected_root_cause=corrected_root_cause,
        original_fix=original_fix,
        corrected_fix=corrected_fix,
        correction_rationale=rationale
    )
    return jsonify({'status': 'success', 'review': saved})

if __name__ == '__main__':
    print("[NetSage AI] Starting Web Dashboard on http://127.0.0.1:5000 ...")
    app.run(host='0.0.0.0', port=5000, debug=True)
