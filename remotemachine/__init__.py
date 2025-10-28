#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         /k-Dispatch/remotemachine/__init__.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Initialization file for the k-Dispatch Core Unit Tests.
#
# @version      1.3
#
# @date         22 June    2021 (created) \n
#               21 January 2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

## @package remotemachine
#  Remote Machine module definition.

# Make the RemoteMachine classes public to be callable
from remotemachine.remote_machine import RemoteMachine, rsync
from remotemachine._barbora       import Barbora
from remotemachine._karolina      import Karolina
from remotemachine._mock          import Mock
from remotemachine._myriad        import Myriad
from remotemachine._bell          import Bell

if __name__ == "__main__":
    import database.models as db
    from common import TPStatus
    import os
    os.chdir('..')
    path = os.path.join(os.getcwd(), 'testfiles')
    os.chdir(os.path.dirname(os.path.realpath(__file__)))
    fileName = "PLAN-EXAMPLE-REAL-DATA.h5"
    tp = db.TreatmentPlan.create(planner=1,
                                 status=db.TreatmentPlanState.get(db.TreatmentPlanState.name == TPStatus.NEW.name),
                                 base_folder_path=path,
                                 plan_file_name=fileName,
                                 hpc=4)
    machine = RemoteMachine.factory("myriad", "testuser", tp)
    #a = machine.getJobStatus('9537368') #9526638
    #print(a)
    print(machine._jobScriptHeader)