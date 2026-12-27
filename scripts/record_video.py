import cv2, time, sys
nom = sys.argv[1]
cap = cv2.VideoCapture(0)
cap.set(3, 1280); cap.set(4, 720)
w, h = int(cap.get(3)), int(cap.get(4))
out = cv2.VideoWriter(nom, cv2.VideoWriter_fourcc(*'mp4v'), 30, (w, h))
t0 = time.time()
print('Enregistrement en cours. Appuyez sur q ou Echap pour arreter.')
while True:
    ok, f = cap.read()
    if not ok: break
    out.write(f)
    aff = f.copy()
    cv2.putText(aff, f'{time.time()-t0:5.1f}s', (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
    cv2.imshow('REC (minuteur non enregistre)', aff)
    if cv2.waitKey(1) & 0xFF in (27, ord('q')): break
cap.release(); out.release(); cv2.destroyAllWindows()
print('Fini :', nom)
