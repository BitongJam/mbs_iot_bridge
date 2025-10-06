# -*- coding: utf-8 -*-
from odoo import fields,models

class MbsIotBridgeDevice(models.Model):
    _name = 'mbs.iot.bridge.device'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name',required=True)
    description = fields.Char()
    device_ip = fields.Char(tracking=True)
    device_port = fields.Integer( tracking=True)
    device_timeout = fields.Float()
    token = fields.Char(help="This field is used for Arduino LED")