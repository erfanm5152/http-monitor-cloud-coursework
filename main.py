import os
import time

import requests
from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy


app = Flask(__name__)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
scheduler = BackgroundScheduler()

read_service_address = os.environ.get("READ_DB_SERVICE_HOST", "localhost")
write_service_address = os.environ.get("WRITE_DB_SERVICE_HOST", "localhost")


app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.environ.get("USERNAME_DB","postgres")}:{os.environ["PASSWORD_DB"]}@{read_service_address}:{os.environ.get("PORT_DB","5432")}/{os.environ.get("NAME_DB","project")}'
app.config['PORT'] = int(os.environ.get('PORT', 5000))
app.config['CRON_INTERVAL'] = int(os.environ.get('CRON_INTERVAL', 60))

db = SQLAlchemy(app)


class Server(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    address = db.Column(db.String(255), nullable=False)
    success = db.Column(db.Integer, default=0)
    failure = db.Column(db.Integer, default=0)
    last_failure = db.Column(db.TIMESTAMP)
    created_at = db.Column(db.TIMESTAMP)

def create_table():
    app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.environ.get("USERNAME_DB", "postgres")}:{os.environ["PASSWORD_DB"]}@{write_service_address}:{os.environ.get("PORT_DB", "5432")}/{os.environ.get("NAME_DB", "project")}'
    with app.app_context():
        db.create_all()

create_table()


@app.route('/api/server', methods=['POST'])
def add_server():
    app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.environ.get("USERNAME_DB", "postgres")}:{os.environ["PASSWORD_DB"]}@{write_service_address}:{os.environ.get("PORT_DB", "5432")}/{os.environ.get("NAME_DB", "project")}'
    data = request.json
    new_server = Server(address=data['address'], created_at=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()))
    db.session.add(new_server)
    db.session.commit()
    return jsonify({'id': new_server.id})


@app.route('/api/server', methods=['GET'])
def get_server_status():
    app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.environ.get("USERNAME_DB", "postgres")}:{os.environ["PASSWORD_DB"]}@{read_service_address}:{os.environ.get("PORT_DB", "5432")}/{os.environ.get("NAME_DB", "project")}'
    server_id = request.args.get('id')
    server = Server.query.get(server_id)
    if server:
        return jsonify({
            'id': server.id,
            'address': server.address,
            'success': server.success,
            'failure': server.failure,
            'last_failure': server.last_failure,
            'created_at': server.created_at
        })
    return jsonify({'error': 'Server not found'}), 404


@app.route('/api/server/all', methods=['GET'])
def get_all_servers_status():
    app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.environ.get("USERNAME_DB", "postgres")}:{os.environ["PASSWORD_DB"]}@{read_service_address}:{os.environ.get("PORT_DB", "5432")}/{os.environ.get("NAME_DB", "project")}'
    servers = Server.query.all()
    result = []
    for server in servers:
        result.append({
            'id': server.id,
            'address': server.address,
            'success': server.success,
            'failure': server.failure,
            'last_failure': server.last_failure,
            'created_at': server.created_at
        })
    return jsonify(result)


def check_server_health():
    app.config[
        'SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.environ.get("USERNAME_DB", "postgres")}:{os.environ["PASSWORD_DB"]}@{write_service_address}:{os.environ.get("PORT_DB", "5432")}/{os.environ.get("NAME_DB", "project")}'
    with app.app_context():
        servers = Server.query.all()
        for server in servers:
            response = "<Failure>"
            try:
                response = requests.get(server.address)
                if response.status_code == 200:
                    server.success += 1
                else:
                    server.failure += 1
                    server.last_failure = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())
            except requests.ConnectionError:
                server.failure += 1
                server.last_failure = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())
            print(f"requests ---> {server.address}  {response}")
        db.session.commit()


if __name__ == '__main__':
    scheduler.add_job(check_server_health, 'interval', minutes=app.config['CRON_INTERVAL'])
    scheduler.start()

    app.run(host="0.0.0.0",port=app.config['PORT'])