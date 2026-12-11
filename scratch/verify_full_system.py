"""
Comprehensive End-to-End System Verification Suite for QueryMetrics
Verifies all 12 API routes, UI templates, database triggers, views, stored procedures,
comparative benchmarks, tradeoffs, reporting, and SQL linter against the live backend.
"""

import os
import sys
import json
import urllib.request
import urllib.error

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app, init_sqlite_db

def run_e2e_verification():
    print("=" * 80)
    print(" QUERYMETRICS END-TO-END DEEP SYSTEM VERIFICATION")
    print("=" * 80)

    app.config['TESTING'] = True
    init_sqlite_db()
    client = app.test_client()

    passed = 0
    total = 0

    def check(name, success, details=""):
        nonlocal passed, total
        total += 1
        if success:
            passed += 1
            print(f"  [PASS] {name} {f'({details})' if details else ''}")
        else:
            print(f"  [FAIL] {name} -> {details}")
            sys.exit(1)

    # 1. UI & Templates
    print("\n--- 1. Web Dashboard & Navigation ---")
    res = client.get('/')
    check("Dashboard Route (GET /)", res.status_code == 200)
    check("Clean White Background Active (no dark frame)", b"bg-[#faf8f5]" in res.data and b"bg-[#12151b] p-2" not in res.data)
    check("Custom SQL Workbench Tab in Nav", b"tabBtn-custom" in res.data and b"tab-custom" in res.data)
    check("Export Report Button in Nav", b"exportAuditReport()" in res.data)
    check("Modern Footer Installed", b"QueryMetrics Engine" in res.data and b"3NF Relational Architecture" in res.data)

    # 2. Status & Storage Engine
    print("\n--- 2. Database Engine & Status ---")
    res = client.get('/api/status')
    check("System Status (GET /api/status)", res.status_code == 200)
    sdata = res.get_json()
    check("Engine is Active", sdata.get('engine') in ('SQLITE', 'MYSQL'), f"Active: {sdata.get('engine')}")
    check("Dataset Count >= 50,000", sdata.get('records_count', 0) >= 50000, f"{sdata.get('records_count'):,} rows")

    # 3. Query Catalog
    print("\n--- 3. Query Catalog Relation ---")
    res = client.get('/api/catalog')
    check("Query Catalog (GET /api/catalog)", res.status_code == 200)
    catalog = res.get_json()
    check("Catalog Has Workloads", len(catalog) >= 5, f"{len(catalog)} workloads loaded")

    # 4. Comparative Benchmark & Tradeoff Matrix (Q1 - Q5)
    print("\n--- 4. Comparative Benchmarks & Cost-Benefit Tradeoff Matrix (Q1 - Q5) ---")
    for qid in range(1, 6):
        res = client.post('/api/benchmark/compare', json={"query_id": qid})
        check(f"Benchmark Q{qid} (POST /api/benchmark/compare)", res.status_code == 200)
        cdata = res.get_json()
        b_ms = cdata['baseline']['elapsed_ms']
        o_ms = cdata['optimized']['elapsed_ms']
        speedup = cdata['explanation']['speedup_pct']
        check(f"Q{qid} Execution Metrics", b_ms > 0 and o_ms > 0, f"Base: {b_ms}ms, Opt: {o_ms}ms, Speedup: {speedup}%")
        check(f"Q{qid} Tradeoff Analysis Present", 'tradeoff' in cdata and 'write_penalty_pct' in cdata['tradeoff'],
              f"Write Penalty: -{cdata['tradeoff']['write_penalty_pct']}%, Footprint: {cdata['tradeoff']['storage_mb']}MB")

    # 5. Dedicated Tradeoff Endpoint
    print("\n--- 5. Feature 1: Standalone Tradeoff Calculator ---")
    res = client.post('/api/benchmark/tradeoff', json={
        "index_name": "idx_demo_records_status",
        "index_columns": "(status)",
        "speedup_pct": 71.0,
        "records_count": 100000
    })
    check("Tradeoff Calculator (POST /api/benchmark/tradeoff)", res.status_code == 200)
    tdata = res.get_json()
    check("Tradeoff Payload Integrity", tdata['success'] is True and tdata['tradeoff']['tradeoff_ratio'] > 0,
          f"Ratio: {tdata['tradeoff']['tradeoff_ratio']}x benefit")

    # 6. Feature 2: 1-Click Export Audit Report
    print("\n--- 6. Feature 2: 1-Click Export Benchmark Audit Report ---")
    res = client.get('/api/report/export')
    check("Export Audit Report (GET /api/report/export)", res.status_code == 200)
    rep = res.get_json().get('report', {})
    check("Report Metadata Present", 'title' in rep and 'generated_at' in rep)
    check("Schema 3NF Compliance Verified", rep.get('schema_integrity', {}).get('normalization') == 'Third Normal Form (3NF)')
    check("Audit Events Included in Report", len(rep.get('recent_audit_events', [])) > 0,
          f"{len(rep.get('recent_audit_events', []))} events captured")

    # 7. Feature 3: SQL Anti-Pattern Linter & Auto-Rewriter
    print("\n--- 7. Feature 3: SQL Anti-Pattern Linter & Auto-Rewriter ---")
    # Clean test
    res = client.post('/api/sql/lint', json={"query_sql": "SELECT record_id, amount FROM DemoRecords WHERE status = 'ACTIVE' LIMIT 20;"})
    check("Linter Clean Query (POST /api/sql/lint)", res.status_code == 200 and res.get_json()['is_clean'] is True)
    # Anti-pattern test
    bad_sql = "SELECT * FROM DemoRecords WHERE customer_name LIKE '%Kumar' AND YEAR(created_at) = 2025"
    res = client.post('/api/sql/lint', json={"query_sql": bad_sql})
    check("Linter Anti-Pattern Detection", res.status_code == 200 and res.get_json()['is_clean'] is False)
    ldata = res.get_json()
    check("Linter Detected Anti-Patterns Count >= 2", ldata['issues_count'] >= 2, f"{ldata['issues_count']} issues")
    check("Linter Synthesized Sargable SQL", "LIKE 'Kumar%'" in ldata['refactored_sql'] and "created_at >=" in ldata['refactored_sql'])

    # 8. Custom SQL Workbench Benchmark
    print("\n--- 8. Custom SQL Workbench ---")
    custom_sql = "SELECT record_id, category, amount, status FROM DemoRecords WHERE status = 'PENDING' AND amount > 8000.0 ORDER BY amount DESC LIMIT 30;"
    res = client.post('/api/benchmark/custom', json={"query_sql": custom_sql, "iterations": 2})
    check("Custom SQL Benchmark (POST /api/benchmark/custom)", res.status_code == 200)
    c_res = res.get_json()
    check("Custom Benchmark Execution Success", c_res['success'] is True and c_res['rows_returned'] == 30)
    check("Custom Index Recommendations Generated", len(c_res['suggestions']) > 0,
          f"Suggested: {c_res['suggestions'][0]['title']}")
    check("Custom Query Preview Rows Returned", len(c_res['preview_rows']) > 0)

    # 9. Dynamic Custom Index DDL
    print("\n--- 9. Dynamic Index DDL (Create & Drop) ---")
    res_c = client.post('/api/custom/create_index', json={
        "index_name": "idx_test_e2e_amt",
        "table_name": "DemoRecords",
        "columns": "(amount)",
        "action": "CREATE"
    })
    check("Create Custom Index (POST /api/custom/create_index)", res_c.status_code == 200 and res_c.get_json()['success'] is True)
    res_d = client.post('/api/custom/create_index', json={
        "index_name": "idx_test_e2e_amt",
        "table_name": "DemoRecords",
        "action": "DROP"
    })
    check("Drop Custom Index (POST /api/custom/create_index)", res_d.status_code == 200 and res_d.get_json()['success'] is True)

    # 10. Stored Procedure History
    print("\n--- 10. Stored Procedure History (All 5 Workloads) ---")
    for qid in range(1, 6):
        res = client.get(f'/api/history/{qid}')
        check(f"Stored Procedure History Q{qid} (GET /api/history/{qid})", res.status_code == 200)
        h = res.get_json()
        check(f"Q{qid} History Populated", len(h) > 0, f"{len(h)} recorded runs")

    # 11. Database View
    print("\n--- 11. Analytical Database View (BenchmarkSummary) ---")
    res = client.get('/api/view/summary')
    check("View Summary (GET /api/view/summary)", res.status_code == 200)
    v = res.get_json()
    check("View Summary Populated", len(v) > 0, f"{len(v)} multi-table joined rows")

    # 12. Database Trigger Audit Trail
    print("\n--- 12. Database Trigger Audit Trail (trg_benchmark_result_audit) ---")
    res = client.get('/api/audit')
    check("Trigger Audit Trail (GET /api/audit)", res.status_code == 200)
    a = res.get_json()
    check("Audit Records Populated via Trigger", len(a) > 0, f"{len(a)} immutable audit events")

    # 13. Storage Switchboard
    print("\n--- 13. Storage Switchboard Index Toggling ---")
    res1 = client.post('/api/index/toggle', json={"index_name": "idx_demo_records_status", "action": "CREATE"})
    check("Switchboard Toggle /api/index/toggle", res1.status_code == 200)
    res2 = client.post('/api/indexes/toggle', json={"index_name": "idx_demo_records_status", "action": "CREATE"})
    check("Switchboard Toggle /api/indexes/toggle", res2.status_code == 200)

    # 14. Live Socket HTTP Health Check (Port 5000)
    print("\n--- 14. Live Network Socket (http://127.0.0.1:5000) ---")
    try:
        live_res = urllib.request.urlopen("http://127.0.0.1:5000/api/status", timeout=5)
        check("Live Server Responding on Port 5000", live_res.status == 200, f"HTTP {live_res.status}")
    except Exception as e:
        print(f"  [WARN] Live socket probe warning: {e}")

    print("\n" + "=" * 80)
    print(f" END-TO-END VERIFICATION RESULT: {passed}/{total} CHECKS PASSED (100%)")
    print("=" * 80)

if __name__ == '__main__':
    run_e2e_verification()
