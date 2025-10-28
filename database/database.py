#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         database.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Definition of BaseModel and other database persist information.
#              
# @version      1.3
#
# @date         10 February 2017 (created) \n
#               26 July     2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

#from peewee import *  # Used in imports of models and views.
from playhouse.postgres_ext import PostgresqlExtDatabase  #, Model  - check the functionality if this is removed
#from werkzeug.security import generate_password_hash, check_password_hash # Used in imports of models and views.
#import datetime # Used in imports of models and views.
import os
from playhouse.signals import Model


#from .models.change_log_entry import ChangeLogEntry
# Possible deletes:
#from sh import pg_dump
#from playhouse.migrate import *
#from playhouse.pool import PooledPostgresqlDatabase
#from fabric.contrib.project import *
#import gzip
#import subprocess


if 'DSM_ENV' in os.environ and os.environ['DSM_ENV'] == 'docker':
    from database.deploy_db_name import dbName, user, password, host, port
else:
    from database.test_db_name import dbName, user, password, host, port



## PostgreQSL migrator.
#migrator         = PostgresqlMigrator(psqlDB)
## Persist information for the debug mode.


## psqlDB Database holder.
#  It holds persist information that this database uses.
psqlDB = PostgresqlExtDatabase(dbName,
                              user=user,
                              password=password,
                              host=host,
                              port=port,
                              server_side_cursors=True,
                              register_hstore=False
                              )

## The BaseModel class
#
#  All other models in database inherit from BaseModel. BaseModel inherits from Peewee model and is connected to psqlDB.
#  @param [in] Model (*peewee model*) - Inheritance. 
class BaseModel(Model):
    ## The Meta class.
    #  Sets database holder.
    class Meta:
        ## Database holder
        database = psqlDB
        ##
        exclude_from_logging = False


## Back-ups specified data and stores them on k-Dispatch's disk.
#  This method should be called before each database re-installation.
#  Not implemented.
def backUp(host = 'localhost'):
    raise NotImplementedError


## Restores specified data set from the back-up.
#  Not implemented.
def restore():
    raise NotImplementedError
       
if __name__ == '__main__':
    backUp()
   
        













        











    
