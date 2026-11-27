import os
import re
import secrets
import sqlite3
import time
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash


def database():
    from flask import current_app
    if 'database' not in g:
        g.database=sqlite3.connect(current_app.config['DATABASE'],timeout=15)
        g.database.row_factory=sqlite3.Row
        g.database.execute('PRAGMA foreign_keys=ON')
    return g.database


def query(sql, params=(), one=False):
    result=database().execute(sql,params)
    if one:
        record=result.fetchone()
        return dict(record) if record else None
    return [dict(record) for record in result.fetchall()]


def stamp():
    return datetime.now(timezone.utc).isoformat()


def field(name, maximum=200, optional=False):
    value=request.form.get(name,'').strip()
    if len(value)>maximum or (not optional and not value):
        abort(400,f'{name.replace("_"," ").capitalize()} is required and must be no longer than {maximum} characters.')
    return value


def day(name, optional=True):
    value=field(name,10,optional)
    if value:
        try:
            parsed=date.fromisoformat(value)
            if parsed.isoformat()!=value: raise ValueError()
        except ValueError:
            abort(400,'Enter a valid date in YYYY-MM-DD format.')
    return value


def choice(name, options):
    value=field(name)
    if value not in options: abort(400,'Choose a valid '+name.replace('_',' ')+'.')
    return value


def private(function):
    @wraps(function)
    def wrapped(*args,**kwargs):
        if not g.user: return redirect(url_for('login'))
        return function(*args,**kwargs)
    return wrapped


def owned(table, record_id):
    if table not in ('projects','applications'): raise ValueError('Invalid table')
    result=query(f'SELECT * FROM {table} WHERE id=? AND user_id=?',(record_id,g.user['id']),True)
    if not result: abort(404,'Record not found.')
    return result


def make_app(product, schema, config=None):
    app=Flask(__name__,template_folder='templates',static_folder='static')
    data=Path(os.environ.get('APP_DATA',Path(__file__).parent/'instance'))
    data.mkdir(parents=True,exist_ok=True)
    secret_file=data/'.secret'
    if not secret_file.exists():
        try:
            fd=os.open(secret_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,'w') as handle: handle.write(secrets.token_hex(32))
        except FileExistsError: pass
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY') or secret_file.read_text(),DATABASE=str(data/'app.db'),PRODUCT=product,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE')=='1',PERMANENT_SESSION_LIFETIME=timedelta(hours=12),MAX_CONTENT_LENGTH=65536,DEMO_MODE=os.environ.get('DEMO_MODE')=='1')
    if config: app.config.update(config)
    with app.app_context():
        database().executescript('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL); CREATE TABLE IF NOT EXISTS attempts(ip TEXT NOT NULL,created REAL NOT NULL);'+schema)
        database().execute('PRAGMA journal_mode=WAL')
        database().commit()
        g.pop('database').close()

    @app.teardown_appcontext
    def close(_error):
        connection=g.pop('database',None)
        if connection: connection.close()

    @app.before_request
    def security():
        session.setdefault('csrf',secrets.token_urlsafe(32))
        g.user=query('SELECT id,name,email FROM users WHERE id=?',(session.get('user_id'),),True)
        if request.method=='POST' and not secrets.compare_digest(request.form.get('csrf',''),session['csrf']):
            abort(403,'Your session expired. Reload the page and try again.')

    @app.after_request
    def headers(response):
        response.headers['X-Frame-Options']='DENY'
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='no-referrer'
        response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        if not request.path.startswith('/static/'): response.headers['Cache-Control']='no-store'
        return response

    @app.context_processor
    def context():
        return dict(product=product,today=date.today().isoformat(),csrf=session.get('csrf',''))

    @app.errorhandler(HTTPException)
    def error(exc):
        return render_template('error.html',title=str(exc.code),message=exc.description),exc.code

    def throttle():
        cutoff=time.time()-900
        with database():
            database().execute('DELETE FROM attempts WHERE created<?',(cutoff,))
            count=query('SELECT COUNT(*) total FROM attempts WHERE ip=?',(request.remote_addr,),True)['total']
            if count>=20: abort(429,'Too many attempts. Try again in 15 minutes.')
            database().execute('INSERT INTO attempts VALUES (?,?)',(request.remote_addr,time.time()))

    @app.route('/login',methods=['GET','POST'])
    def login():
        if request.method=='POST':
            throttle()
            user=query('SELECT * FROM users WHERE email=?',(field('email',254).lower(),),True)
            password=field('password',128)
            if not user or not check_password_hash(user['password'],password):
                return render_template('auth.html',register=False,error='Email or password is incorrect.'),401
            session.clear();session.update(user_id=user['id'],csrf=secrets.token_urlsafe(32));session.permanent=True
            return redirect('/')
        return render_template('auth.html',register=False)

    @app.route('/register',methods=['GET','POST'])
    def register():
        if request.method=='POST':
            throttle()
            name,address,password=field('name',100),field('email',254).lower(),field('password',128)
            if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',address): abort(400,'Enter a valid email address.')
            if len(password)<12: abort(400,'Use a password with at least 12 characters.')
            try:
                with database():
                    user_id=database().execute('INSERT INTO users(name,email,password) VALUES (?,?,?)',(name,address,generate_password_hash(password))).lastrowid
            except sqlite3.IntegrityError: return render_template('auth.html',register=True,error='This email is already registered.'),409
            session.clear();session.update(user_id=user_id,csrf=secrets.token_urlsafe(32));session.permanent=True
            return redirect('/')
        return render_template('auth.html',register=True)

    @app.post('/logout')
    def logout():
        session.clear();return redirect('/login')

    @app.get('/demo')
    def demo():
        if not app.config['DEMO_MODE']: abort(404)
        user=query("SELECT id FROM users WHERE email='demo@local.invalid'",one=True)
        if not user: abort(404,'Run seed_demo.py first.')
        session.clear();session.update(user_id=user['id'],csrf=secrets.token_urlsafe(32));return redirect('/')

    @app.get('/health')
    def health():
        database().execute('SELECT 1');return {'status':'ok'}

    return app
