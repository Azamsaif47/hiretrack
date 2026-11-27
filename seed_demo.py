import secrets
from datetime import date,timedelta
from werkzeug.security import generate_password_hash
from app import app
from core import database,query,stamp

with app.app_context():
    if query("SELECT id FROM users WHERE email='demo@local.invalid'",one=True):
        print('Demo already exists; unchanged.')
    else:
        with database():
            user=database().execute('INSERT INTO users(name,email,password) VALUES (?,?,?)',('Maya · Demo','demo@local.invalid',generate_password_hash(secrets.token_urlsafe(32)))).lastrowid
            samples=[('Northstar','Senior Product Engineer','Toronto · Hybrid','interview',1),('Fieldwork','Full-stack Developer','Remote','applied',0),('Lumen','Software Engineer','Toronto','interview',3),('Common Ground','Platform Engineer','Remote','saved',5),('Orbit','Backend Engineer','Waterloo · Hybrid','offer',2),('Forma','Product Developer','Remote','applied',-1),('Gather','Frontend Engineer','Toronto','closed',None)]
            for i,(company,role,location,stage,followup) in enumerate(samples):
                application=database().execute('INSERT INTO applications(user_id,company,role,location,url,stage,contact,follow_up,notes,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(user,company,role,location,'',stage,'',(date.today()+timedelta(days=followup)).isoformat() if followup is not None else '', 'Discuss the team’s approach to shipping small changes, ownership, and customer feedback. These are fictional demonstration opportunities.',stamp(),stamp())).lastrowid
                database().execute('INSERT INTO activities(application_id,body,created_at) VALUES (?,?,?)',(application,'Added opportunity to the pipeline.',stamp()))
                if stage=='interview':database().execute('INSERT INTO interviews(application_id,title,day,time,timezone,notes) VALUES (?,?,?,?,?,?)',(application,'Technical conversation' if i==0 else 'Meet the team',(date.today()+timedelta(days=i+1)).isoformat(),'14:00','America/Toronto','Prepare two examples of a difficult technical tradeoff.'))
        print('Created 7 fictional opportunities. Enable DEMO_MODE=1 and visit /demo locally.')
