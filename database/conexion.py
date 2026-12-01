
import os
from dotenv import load_dotenv
from pymongo import MongoClient



ruta = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ruta, '.env'))

usuario = os.getenv('MONGO_USER')
clave = os.getenv('MONGO_PASSWORD')

if not usuario or not clave:
    raise ValueError('Faltan las credenciales de MongoDB en el .env.')


conex = MongoClient(
    host=os.getenv('MONGO_HOST', 'localhost'),
    port=int(os.getenv('MONGO_PORT', '27017')),
    username=usuario,
    password=clave,
    authSource=os.getenv('MONGO_AUTH_SOURCE', 'admin'),
    serverSelectionTimeoutMS=5000
)



def contextDB():
    conexDB = conex[os.getenv('MONGO_DB', 'ley_caldera')]
    return conexDB
