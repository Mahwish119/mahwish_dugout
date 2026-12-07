from fastapi.testclient import TestClient
from dugout.api import app
 
client = TestClient(app)
 
def test_health_is_ok():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_illegal_team_is_refused(illegal_body):
    response = client.post('/teams', json=illegal_body)
    assert response.status_code == 400
    assert 'franchise' in str(response.json())

def test_illegal_team_is_refused(illegal_body):
    response = client.post('/teams', json=illegal_body)
    assert response.status_code == 400
    assert 'franchise' in str(response.json())