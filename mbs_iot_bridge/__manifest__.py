{
    'name': 'mbs_iot_bridge',
    'version': '19.0.1.0.0',  
    'author': 'James Michel Ortiz',
    'category': 'Tools',
    'license': 'LGPL-3', 
    'external_dependencies':{
        'python':['httpx']
    },
    'depends': [
        'base','web','mail'
    ],
    'data':[
        'data/data_res_groups.xml',
        'security/ir.model.access.csv',
        'views/mbs_iot_bridge_device.xml',
        'views/mbs_iot_bridge_logs.xml'
    ],
    'auto_install': False,
    'application': True,
    'installable': True,

}