import os
from urllib.parse import urlsplit
from flask import abort, flash, g, jsonify, redirect, render_template, request
from core import database, query, stamp, field, day, choice, private, owned, make_app

SCHEMA='''
CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),company TEXT NOT NULL,role TEXT NOT NULL,location TEXT NOT NULL,url TEXT NOT NULL,stage TEXT NOT NULL CHECK(stage IN ('saved','applied','interview','offer','closed')),contact TEXT NOT NULL,follow_up TEXT NOT NULL,notes TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY,application_id INTEGER NOT NULL REFERENCES applications(id),body TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS interviews(id INTEGER PRIMARY KEY,application_id INTEGER NOT NULL REFERENCES applications(id),title TEXT NOT NULL,day TEXT NOT NULL,time TEXT NOT NULL,timezone TEXT NOT NULL,notes TEXT NOT NULL,completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1)));
CREATE INDEX IF NOT EXISTS applications_owner ON applications(user_id);
CREATE INDEX IF NOT EXISTS activity_application ON activities(application_id);
CREATE INDEX IF NOT EXISTS interviews_application ON interviews(application_id);
'''
STAGES=('saved','applied','interview','offer','closed')


def create_app(config=None):
    app=make_app('HireTrack',SCHEMA,config)

    def values():
        url=field('url',2000,True)
        if url:
            try:
                parsed=urlsplit(url)
                if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password: raise ValueError()
            except ValueError:abort(400,'Use a valid http or https job URL without embedded credentials.')
        return (field('company',150),field('role',150),field('location',150,True),url,choice('stage',STAGES),field('contact',200,True),day('follow_up'),field('notes',10000,True))

    @app.get('/')
    @private
    def index():
        applications=query('SELECT * FROM applications WHERE user_id=? ORDER BY stage="closed",follow_up="",follow_up,updated_at DESC,id DESC',(g.user['id'],))
        stage=request.args.get('stage','all')
        if stage not in (*STAGES,'all'):stage='all'
        search=request.args.get('q','').strip()[:200]
        visible=[a for a in applications if (stage=='all' or a['stage']==stage) and search.lower() in (a['company']+' '+a['role']).lower()]
        interviews=query('SELECT i.*,a.company,a.role FROM interviews i JOIN applications a ON a.id=i.application_id WHERE a.user_id=? AND i.completed=0 ORDER BY i.day,i.time',(g.user['id'],))
        followups=sorted([a for a in applications if a['follow_up'] and a['stage']!='closed'],key=lambda a:a['follow_up'])
        return render_template('index.html',title='Applications',applications=applications,visible=visible,stage=stage,search=search,stages=STAGES,interviews=interviews,followups=followups)

    @app.route('/new',methods=['GET','POST'])
    @private
    def new_application():
        if request.method=='POST':
            data=values()
            with database():
                application_id=database().execute('INSERT INTO applications(user_id,company,role,location,url,stage,contact,follow_up,notes,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(g.user['id'],*data,stamp(),stamp())).lastrowid
                database().execute('INSERT INTO activities(application_id,body,created_at) VALUES (?,?,?)',(application_id,'Application added to '+data[4]+'.',stamp()))
            flash('Application saved.');return redirect(f'/applications/{application_id}')
        return render_template('form.html',title='Add application',application=None,stages=STAGES)

    @app.get('/applications/<int:application_id>')
    @private
    def detail(application_id):
        application=owned('applications',application_id)
        return render_template('detail.html',title=application['company'],application=application,activities=query('SELECT * FROM activities WHERE application_id=? ORDER BY id DESC',(application_id,)),interviews=query('SELECT * FROM interviews WHERE application_id=? ORDER BY day,time',(application_id,)),stages=STAGES)

    @app.route('/applications/<int:application_id>/edit',methods=['GET','POST'])
    @private
    def edit(application_id):
        application=owned('applications',application_id)
        if request.method=='POST':
            data=values()
            with database():
                database().execute('UPDATE applications SET company=?,role=?,location=?,url=?,stage=?,contact=?,follow_up=?,notes=?,updated_at=? WHERE id=?',(*data,stamp(),application_id))
                note=f'Stage changed from {application["stage"]} to {data[4]}.' if application['stage']!=data[4] else 'Application details updated.'
                database().execute('INSERT INTO activities(application_id,body,created_at) VALUES (?,?,?)',(application_id,note,stamp()))
            flash('Application updated.');return redirect(f'/applications/{application_id}')
        return render_template('form.html',title='Edit application',application=application,stages=STAGES)

    @app.post('/applications/<int:application_id>/stage')
    @private
    def change_stage(application_id):
        application=owned('applications',application_id)
        stage=choice('stage',STAGES)
        with database():
            database().execute('UPDATE applications SET stage=?,updated_at=? WHERE id=?',(stage,stamp(),application_id))
            database().execute('INSERT INTO activities(application_id,body,created_at) VALUES (?,?,?)',(application_id,f'Stage changed from {application["stage"]} to {stage}.',stamp()))
        flash('Pipeline updated.');return redirect(f'/applications/{application_id}')

    @app.post('/applications/<int:application_id>/notes')
    @private
    def add_note(application_id):
        owned('applications',application_id)
        with database():database().execute('INSERT INTO activities(application_id,body,created_at) VALUES (?,?,?)',(application_id,field('body',5000),stamp()))
        flash('Note saved.');return redirect(f'/applications/{application_id}')

    @app.post('/applications/<int:application_id>/interviews')
    @private
    def schedule(application_id):
        owned('applications',application_id)
        interview_day=day('day',False)
        interview_time=field('time',5)
        from datetime import time
        try:
            if time.fromisoformat(interview_time).strftime('%H:%M')!=interview_time:raise ValueError()
        except ValueError:abort(400,'Enter a valid interview time.')
        timezone=field('timezone',100)
        from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
        try:ZoneInfo(timezone)
        except (ZoneInfoNotFoundError,ValueError):abort(400,'Use an IANA time zone such as America/Toronto or UTC.')
        with database():
            database().execute('INSERT INTO interviews(application_id,title,day,time,timezone,notes) VALUES (?,?,?,?,?,?)',(application_id,field('title',150),interview_day,interview_time,timezone,field('notes',5000,True)))
            database().execute('INSERT INTO activities(application_id,body,created_at) VALUES (?,?,?)',(application_id,f'Interview scheduled for {interview_day} at {interview_time} ({timezone}).',stamp()))
        flash('Interview saved.');return redirect(f'/applications/{application_id}')

    @app.post('/interviews/<int:interview_id>/complete')
    @private
    def complete(interview_id):
        interview=query('SELECT * FROM interviews WHERE id=?',(interview_id,),True)
        if not interview:abort(404)
        owned('applications',interview['application_id'])
        with database():database().execute('UPDATE interviews SET completed=? WHERE id=?',(0 if interview['completed'] else 1,interview_id))
        flash('Interview updated.');return redirect(f'/applications/{interview["application_id"]}')

    @app.get('/export')
    @private
    def export():
        applications=query('SELECT * FROM applications WHERE user_id=?',(g.user['id'],))
        for application in applications:
            application.pop('user_id')
            application['activities']=query('SELECT body,created_at FROM activities WHERE application_id=?',(application['id'],))
            application['interviews']=query('SELECT title,day,time,timezone,notes,completed FROM interviews WHERE application_id=?',(application['id'],))
        response=jsonify(applications=applications);response.headers['Content-Disposition']='attachment; filename="hiretrack-export.json"';return response

    return app


app=create_app()
if __name__=='__main__':app.run(host='127.0.0.1',port=int(os.environ.get('PORT',5059)))
