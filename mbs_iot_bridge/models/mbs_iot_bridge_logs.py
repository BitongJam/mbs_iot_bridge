# -*- coding: utf-8 -*-
from odoo import fields,models

class MbsIotBridgeLogs(models.Model):
    _name = 'mbs.iot.bridge.logs'

    name = fields.Char(string='Name')
    description = fields.Char()