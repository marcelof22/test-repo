#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         allocation_state.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Allocation State model definition. 
#              
# @version      1.3
#
# @date         19 December 2018 (created) \n
#               26 June     2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from database.database import BaseModel
from peewee import AutoField, TextField

## The AllocationState class.
#
#  Defines the AllocationState Peewee model - allocation status. 
#  @param [in] BaseModel (*peewee model*) - Inheritance.             
class AllocationState(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------             
    ## Identifier.
    id    = AutoField()
    ## Allocation state name (unique).
    label = TextField(unique=True)


    class Meta:
        exclude_from_logging = True
