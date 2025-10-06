from odoo import http
from odoo.http import request
import socket
import json
import base64
import binascii
import httpx
import asyncio


class IotController(http.Controller):

    def _log_print_request(self, printer_id, message):
        request.env['mbs.iot.bridge.logs'].sudo().create({
            'name': "ZPL Print request",
            'description': f"Device: {printer_id}, Content: {message}",
        })

    @http.route('/iot/print-service', type='json', auth='none', csrf=False, methods=['POST'])
    def print_service(self, **kwargs):
        """
        Send ZPL label to a network printer.

        JSON-RPC POST params:

        {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "printer_id": "printer_001",   # str, required, the name of the printer in Odoo
                "print_label": "^XA^FO50,50^ADN,36,20^FDHello^FS^XZ"  # str, required, ZPL label content
            },
            "id": 1
        }

        Returns JSON-RPC response:

        Success:
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "status": "success",
                "printer_id": "printer_001"
            }
        }

        Error examples:

        Missing parameters:
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "status": "error",
                "error": "Missing 'printer_id'"
            }
        }

        Printer not registered:
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "status": "error",
                "error": "Printer: \"printer_001\" not Registered"
            }
        }

        Printer offline/unreachable:
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "status": "offline ([Errno 111] Connection refused)",
                "error": "Printer: \"printer_001\" offline or unreachable"
            }
        }
        """

        printer_id = kwargs.get("printer_id")
        print_label = kwargs.get("print_label")

        # Validate input
        if not printer_id:
            error = "Missing 'printer_id' parameter"
            self._log_print_request("None", error)
            return {"status": "error", "error": error}

        if not print_label:
            error = "Missing 'print_label' parameter"
            self._log_print_request(printer_id, error)
            return {"status": "error", "error": error}

        # Lookup printer
        printer = request.env['mbs.iot.bridge.device'].sudo().search([('name', '=', printer_id)], limit=1)
        if not printer:
            error = f'Printer "{printer_id}" not Registered'
            self._log_print_request(printer_id, error)
            return {"status": "error", "error": error}

        # Prepare ZPL data
        try:
            zpl_data = print_label.encode("utf-8")
        except (TypeError, binascii.Error) as e:
            error = f"Failed to encode ZPL content: {str(e)}"
            self._log_print_request(printer_id, error)
            return {"status": "error", "error": error}

        # Send to printer
        try:
            sock = socket.create_connection((printer.device_ip, printer.device_port), timeout=printer.device_timeout)
            sock.sendall(zpl_data)
            sock.close()
        except Exception as e:
            error = f"Printer offline or unreachable: {str(e)}"
            self._log_print_request(printer_id, error)
            return {"status": "offline", "error": error}

        # Log success
        self._log_print_request(printer_id, "Content sent successfully")

        return {"status": "success", "printer_id": printer_id}
    

    #NOTE: Not tested.. all i do is try to migrate from the fast api .. as close as much
    @http.route('/iot/led-service',type='json',auth='none',csrf=False,methods=['POST'])
    def led_service(self,**kwargs):
        #NOTE: is better to put the led_token or any token required by the hardware to the mbs_iot_bridge_device for value flexibility
        led_token = False
        device_id =  kwargs.get("device_id")
        command = kwargs.get("command")
        x_token = request.httprequest.headers.get('X-Token')

        if not x_token:
            error =  "Missing X-Token"
            self._log_print_request(device_id,error)
            return {"status":"error","error":error}
           
        
        if not device_id:
            error = "Missing device_id"
            self._log_print_request(device_id, error)
            return {"status":"error","error":error}
        
        if not command:
            error = "Missing command"
            self._log_print_request(device_id, error)
            return {"status":"error","error":error}
        
        config = request.env["mbs.iot.bridge.device"].sudo().search([('name','=',device_id)],limit = 1)
        if not config:
            error = f'Device "{device_id}" not Registered'
            self._log_print_request(config, error)
            return {"status": "error", "error": error}
        
        led_token = config.token

        if x_token != led_token:
            error = "Invalid Token"
            self._log_print_request(device_id, error)
            return {"status":"error","error":error}
        
        if not led_token:
            error = f'Device Token is missing for Device'
            self._log_print_request(device_id, error)
            return {"status": "error", "error": error}

        try:
            cmd = base64.b64decode(command)
        except(TypeError, binascii.Error) as e:
            error = '⚠️ ERROR: Command base64 decode: %s', e
            self._log_print_request(config, error)
            return {
                'success': False,
                'error': 'Unable to decode command from base64'
            }

        result = asyncio.run(self._send_to_arduino(config, led_token, cmd))

        # Log result
        if result.get("status") == "success":
            self._log_print_request(device_id, "Content sent successfully")
        else:
            self._log_print_request(device_id, result.get("error", "Unknown error"))

        return result
    
        
        
    async def _send_to_arduino(self, config, led_token, cmd):
        headers = {
            'Authorization': f'Bearer {led_token}',
            'Content-Type': 'application/octet-stream',
            'Accept': 'application/json, text/plain, */*',
        }

        url = "http://%s:%s/cmd"%(config.device_ip,config.device_port)
        try:
            async with httpx.AsyncClient(timeout=config.device_timeout) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    content=f'MBS_LED{cmd.decode("utf-8")}',
                )
            if response.status_code == 200:
                self._log_print_request(config.name, "Content sent successfully")
                return {'status': "success", 'device_id': config.name}
            else:
                error = f'Arduino POST failed: {response.status_code}'
                self._log_print_request(config.name, error)
                return {'status': "error", 'error':error}
        except httpx.RequestError as e:
            error = "HTTP request to Arduino failed: %s", e
            self._log_print_request(config, error)
            return {'status': "error", 'error': 'Unable to reach Arduino'}
        
    #NOTE: only device searching for scale is put... because according in the instruction.. ignore references with serial communication
    @http.route('/iot/read-scale/<string:scale_id>',type='http',auth='none',csrf=False,methods=['GET'])
    def read_scale(self,scale_id, **kwargs):
        scale = request.env["mbs.iot.bridge.device"].sudo().search([('name','=',scale_id)],limit=1)
        if not scale:
            error = f'Scale Device "{scale_id}" not Registered'
            self._log_print_request(scale, error)
            # return {"status": "error", "error": error}
            return request.make_json_response({
                    "status": "error",
                    "error": error
                })
            
        self._log_print_request(scale_id, "Content sent successfully")
        data = {
            "status": "success",
            "message": "%s Scale found and ready"%scale_id
        }

        return request.make_json_response(data)
