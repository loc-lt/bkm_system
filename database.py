from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow,fields
import pyodbc
from pyodbc import Error
import time
ma = Marshmallow()

class KnifeCNCSystem(ma.Schema):
    class Meta:
        fields=('Machine','ToolHolder','Length','Toollife_limit')

KnifeCNC=KnifeCNCSystem()
Knife_CNC=KnifeCNCSystem(many=True)