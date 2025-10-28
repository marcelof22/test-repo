#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         dependencygraph/__init__.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Initialization file of the Dependency graph module.
#              
# @version      1.2
#
# @date         03 July     2019 (created) \n
#               10 December 2020 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

## @package dependencygraph
#  Dependency Graph module definition.

# Make the Dependency Graph classes public to be callable
from dependencygraph.dependency_graph    import DependencyGraph
from dependencygraph._kwave0_workflow    import Kwave0Workflow
from dependencygraph._kwave1_workflow    import Kwave1Workflow
from dependencygraph._kwave2_workflow    import Kwave2Workflow
from dependencygraph._hifu_workflow      import HifuWorkflow
from dependencygraph._neurostim_workflow import NeurostimWorkflow
from dependencygraph._mock_workflow      import MockWorkflow

if __name__ == "__main__":
    import database.models as db
    from common import TPStatus
    from remotemachine import RemoteMachine
    from mediumparameters import MediumParameters
    import os
    path = '/home/macek/Devices/morse/tmp'
    fileName = 'PLAN-ARTIFICIAL-DATA-SINGLE-ELEMENT.h5'
    tp = db.TreatmentPlan.create(planner=1,
                                 status=db.TreatmentPlanState.get(db.TreatmentPlanState.name == TPStatus.NEW.name),
                                 base_folder_path=path,
                                 plan_file_name=fileName,
                                 hpc=2,
                                 allocation = 2)
    machine = RemoteMachine.factory("barbora", "icudova", tp)
    medium = MediumParameters.factory(os.path.join(path, fileName))
    medium()
    graph = DependencyGraph.factory('neurostim')
    graph("", [db.Allocation.get(db.Allocation.id == 2)], tp, medium, (1))
    graph.generateJobScripts(medium, machine)