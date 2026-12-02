from venturelens.storage import write_json,read_json
from fixtures.builders import financial_rows

def test_numpy_boolean_diagnostic_is_serializable(tmp_path):
    d=financial_rows()
    value=d.revenue_recent.to_numpy().any()
    path=tmp_path/'diagnostic.json'
    write_json(path,{'converged':value})
    assert read_json(path)['converged'] is True
