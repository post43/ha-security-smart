"""One private IPv4 address, one status read per protocol, no discovery."""
from ipaddress import IPv4Address, IPv4Network
import logging
import json
from hashlib import blake2s
from secrets import token_bytes

NETWORKS=tuple(IPv4Network(s) for s in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
VERSIONS=("3.3","3.4","3.5")
FIELDS={23:"telnet_state",32:"master_state",33:"master_information",24:"zone_attribute",26:"alarm_msg",36:"sub_class",37:"sub_type",
        38:"sub_admin",39:"sub_state",101:"notification_msg"}
_salt=token_bytes(16)


def host(value):
    addr=IPv4Address(value)
    if not any(addr in net and addr not in (net.network_address,net.broadcast_address) for net in NETWORKS):
        raise ValueError
    return str(addr)


def connect(uid,address,key,version):
    import tinytuya
    quiet=logging.Logger("security_smart.private")
    quiet.disabled=True

    class Reader(tinytuya.Device):
        def _device_logger(self, logger):
            return quiet

    return Reader(uid,address,key,version=float(version),connection_timeout=3,
                  connection_retry_limit=1,send_retry_limit=0,persist=False)


def status(uid,address,key,version,factory=connect,errors=None):
    device=None
    try:
        if version not in VERSIONS or not uid or not isinstance(key,str) or len(key.encode())!=16:
            return None
        device=factory(uid,host(address),key,version)
        reply=device.status()
        if errors is not None and isinstance(reply,dict) and reply.get("Err"):
            errors[version]={"901":"network","902":"timeout","905":"offline","914":"key_version",
                "900":"protocol","904":"protocol","908":"protocol"}.get(str(reply["Err"]),"invalid")
        if not isinstance(reply,dict) or reply.get("Err") or reply.get("devId",uid)!=uid:
            return None
        values=reply.get("dps")
        if isinstance(values,dict):
            return {int(k):v for k,v in values.items() if str(k).isascii()
                    and str(k).isdigit() and 0<int(k)<=255} or None
    except Exception:
        return None
    finally:
        if device is not None:
            try:
                device.close()
            except Exception:
                pass
    return None


def summarize(values,cloud,previous):
    # Keep only process-local fingerprints for change detection.
    current={k:blake2s(json.dumps(v,default=str).encode(),key=_salt).digest()
             for k,v in values.items()}
    rows=[]
    for k in sorted(set(FIELDS)|set(values)|set(previous or {})):
        name=FIELDS.get(k)
        label="absent"
        if k in values:
            label="first" if previous is None else "new" if k not in previous else (
                "same" if previous[k]==current[k] else "changed")
        elif previous and k in previous:
            label="missing"
        compare=None
        if name in cloud and values.get(k) is not None and cloud[name] is not None:
            compare=str(values[k])==str(cloud[name])
        value=None
        if k in (24,36,37,39) and str(values.get(k)) in (
                {str(i) for i in range(256)}|{"Normal","Delay","Home","Off","HomeDelay","24Hours","24HoursMute"}):
            value=str(values[k])
        if k == 32 and values.get(k) in ("normal", "alarm"):
            value = values[k]
        if k == 23 and str(values.get(k)) in ("1", "2", "3", "4"):
            value = str(values[k])
        if k == 33 and isinstance(values.get(k), str):
            size = len(values[k].encode("utf-8", errors="surrogatepass"))
            value = f"{size} byte UTF-8" if size else "Vuoto"
        rows.append(dict(dp=k,name=name,value=value,result=label,equal=compare))
    return rows,current


def network_check(router,address):
    """Fixed ICMP checks and one TCP connect. Run only in the executor."""
    import socket
    from icmplib import ping,SocketPermissionError
    router,address=host(router),host(address)
    if router==address:
        raise ValueError
    results=[]
    for target in (router,address):
        source=None
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.connect((target,6668))
                source=sock.getsockname()[0]
        except OSError:
            pass
        try:
            try:
                reply=ping(target,count=2,interval=.3,timeout=1,privileged=False)
            except SocketPermissionError:
                reply=ping(target,count=2,interval=.3,timeout=1,privileged=True)
            result="ok" if reply.is_alive else "silent"
        except Exception:
            result="unavailable"
        results.append(dict(target=target,source=source,icmp=result))
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
            sock.settimeout(4)
            try:
                sock.connect((address,6668))
                tcp="open"
            finally:
                actual=sock.getsockname()[0]
                if actual!="0.0.0.0":
                    results[1]["source"]=actual
    except TimeoutError:
        tcp="timeout"
    except ConnectionRefusedError:
        tcp="refused"
    except OSError:
        tcp="network"
    return dict(checks=results,tcp=tcp)
