#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         hpc_state.py
#
# @author	Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
# 	        martajaros@fit.vutbr.cz
#
# @brief        The HPC State model definition. 
#              
# @version      1.0
#
# @date         19 December 2018 (created) \n
#               26 June     2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from database.database import BaseModel
from peewee import AutoField, TextField

## The HpcState class.
#
#  Defines the HPC State Peewee model.        
#  @param [in] BaseModel (*peewee model*) - Inheritance.   
class HpcState(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------            
    ## Identifier.
    id    = AutoField()
    ## State name (unique).
    label = TextField(unique=True)


    class Meta:
        exclude_from_logging = True
    
  
