#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         hpc_queue.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The HPC Queue model definition. 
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
from .hpc import Hpc
from peewee import AutoField, ForeignKeyField, TextField, IntegerField, FloatField, BooleanField

## The HpcQueue class.
#
#  Defines the HPC Queue Peewee model - available queues on the remote machine and their parameters.      
#  @param [in] BaseModel (*peewee model*) - Inheritance.    
class HpcQueue(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------            
    ## Queue identifier.
    id             = AutoField()
    ## HPC identifier. Foreign key to the HPC model.
    hpc            = ForeignKeyField(Hpc, null=False)
    ## Queue name.
    name           = TextField()
    ## Queue's maximum wallclock time.
    max_wall_clock = IntegerField() 
    ## Available number of nodes in the queue.
    nodes_number   = IntegerField() 
    ## Cost compensation.
    cost_factor    = FloatField(default=1.0)
    ## Number of CPUs in a node
    ncpus          = IntegerField()
    ## CPU memory or GPU memory in case of GPU-accelerated nodes in GB
    memory         = FloatField(null=True)
    ## Flag whether the queue is disabled or enabled
    enabled        = BooleanField(default=True)
    
    ## Getter of the cost factor.
    #  @param   self The object pointer.
    #  @rtype   float
    #  @return  Queue's cost factor.
    @property
    def costFactor(self):
        return(self.cost_factor)
        
    ## Setter of the cost factor.
    #  @param       self        The object pointer.
    #  @param [in]  costFactor  (*float*) - Queue's cost factor.    
    @costFactor.setter
    def costFactor(self, costFactor):
        self.cost_factor = costFactor
        self.save()        
        
    ## Getter of the number of nodes.
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Number of nodes.
    @property
    def nodesNumber(self):
        return(self.nodes_number)
        
    ## Setter of the number of nodes.
    #  @param       self    The object pointer.
    #  @param [in]  nodes   (*int*) - Number of nodes.    
    @nodesNumber.setter
    def nodesNumber(self, nodes):
        self.nodes_number = nodes        
        self.save()
        
    ## Getter of the maximum wall-clock time.
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Maximum queue wall-clock time in minutes.
    @property
    def maxWallClock(self):
        return(self.max_wall_clock)    
        
    ## Setter of the maximum wall-clock time.
    #  @param       self The object pointer.
    #  @param [in]  max  (*int*) - Maximum wall-clock (minutes).
    @maxWallClock.setter
    def maxWallClock(self, max):
        self.max_wall_clock = max            
        self.save()
        
    ## Getter of the name of the HPC (human readable string).
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Queue name.
    @property
    def queueName(self):
        return(self.name)   
        
    ## Setter of the name of the HPC (human readable string).
    #  @param       self The object pointer.
    #  @param [in]  name (*string*) - Human readable queue name.    
    @queueName.setter
    def queueName(self, name):
        self.name = name
        self.save()

    ## Getter of the number of CPUs in one node.
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Number of CPUs.
    @property
    def cpusNumber(self):
        return(self.ncpus)

    ## Getter of the CPU/GPU memory.
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Memory in GB.
    @property
    def usableMemory(self):
        return(self.memory)
