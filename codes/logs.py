from . import log


Check_log = log.log('Check')

Plugins_log = log.log('Plugins')

Warning_log = log.log('Warning')

log.BasicConfig(level=log.StrLevel.DEBUG, format='{time} - {level} - {name} : {message}')
