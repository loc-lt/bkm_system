from flask.json import jsonify
from constants.http_status_code import HTTP_404_NOT_FOUND, HTTP_500_INTERNAL_SERVER_ERROR
from flask import Flask, config, redirect
import os
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flasgger import Swagger, swag_from
from config.swagger import template, swagger_config

from controller.users import users
from controller.roles import roles
from controller.permissions import permissions
from controller.control_plan import control_plan
from controller.fmea import fmea

app = Flask(__name__, instance_relative_config=True)
app.config.from_mapping(
            SECRET_KEY=os.environ.get("SECRET_KEY"),
            JWT_SECRET_KEY=os.environ.get('JWT_SECRET_KEY'),
            SWAGGER={
                'title': "Bookmarks API",
                'uiversion': 3
            }
        )
JWTManager(app)
CORS(app)

app.register_blueprint(users)
app.register_blueprint(roles)
app.register_blueprint(permissions)
app.register_blueprint(control_plan)
app.register_blueprint(fmea)

Swagger(app, config=swagger_config, template=template)

@app.errorhandler(HTTP_404_NOT_FOUND)
def handle_404(e):
    return jsonify({'error': 'Not found'}), HTTP_404_NOT_FOUND
@app.errorhandler(HTTP_500_INTERNAL_SERVER_ERROR)
def handle_500(e):
    return jsonify({'error': 'Something went wrong, we are working on it'}), HTTP_500_INTERNAL_SERVER_ERROR

if __name__ == "__main__":
    app.run(host='0.0.0.0',debug=True,port=1500)