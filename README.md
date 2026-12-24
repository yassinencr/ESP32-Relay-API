# ESP32 – MicroPython Commands

## 1. Upload code (esp.py → main.py)
```powershell
python -m mpremote connect COM3 fs cp esp.py :main.py
```

## 2. Reset ESP32
```powershell
python -m mpremote connect COM3 reset
```

## 3. Monitor serial logs (REPL)
```powershell
python -m mpremote connect COM3 repl
```

## 4. Execute main.py manually

Inside the MicroPython REPL:
```python
exec(open("main.py").read())
```

## 5. Check files on ESP32
```powershell
python -m mpremote connect COM3 fs ls
```

## 6. Display main.py content
```powershell
python -m mpremote connect COM3 fs cat :main.py
```

## 7. Check Python syntax (Windows)
```powershell
python -m py_compile esp.py
```

## 8. Test ESP32 network connection
```powershell
ping 192.168.11.201
```

## 9. Test API port
```powershell
Test-NetConnection 192.168.11.201 -Port 81
```

## 10. Exit REPL

Press: `Ctrl + ]`

## Normal workflow

1. Edit `esp.py`.
2. Check syntax with `python -m py_compile esp.py`.
3. Upload using command 1.
4. Reset using command 2.
5. Reconnect using command 3 to monitor startup logs.

**Note:** Keep the serial monitor open to see ESP32 logs.
