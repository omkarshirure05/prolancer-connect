import sqlite3 as sq

database = 'prolancer.db'

def getDbConnection():
    return sq.connect(database)