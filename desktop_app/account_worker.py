"""Account process entry point. Only send serializable results to the parent."""
from types import SimpleNamespace
import cloud, migration, i18n
from i18n import lang as L

def worker(sender,language,op,data,args):
    i18n.set_language(language)
    try:
        if op in ('sync','restore'):
            st=SimpleNamespace(data=data,book=data['book'],me=migration.identity(data['key']))
            result=cloud.sync(st,op=='restore',upgrade_legacy=args.get('upgrade_legacy',False))
        else:result=cloud.request(op,data,**args)
        sender.send((True,result))
    except cloud.LegacyBackup:sender.send((False,'legacy_backup'))
    except cloud.Problem as error:sender.send((False,str(error)))
    except Exception:sender.send((False,L('操作失败，请检查网络和服务配置。','Check network and service configuration.')))
    finally:sender.close()
