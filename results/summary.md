F1condition                                    model  accuracy  precision  recall     f1    auc  face_detection_rate  infer_ms_per_img  train_s
    clean     B. Random Forest (HOG, from scratch)    0.9978     0.9978  0.9978 0.9978 1.0000                  NaN            1.0525  29.0606
    clean                    A. MediaPipe + r�gles    0.5967     0.5672  0.8156 0.6691 0.6641               1.0000           26.7495  10.5945
    clean C. Random Forest (indicateurs MediaPipe)    0.9389     0.9322  0.9467 0.9394 0.9834               1.0000           26.7495   3.4295
 lowlight     B. Random Forest (HOG, from scratch)    0.9944     1.0000  0.9889 0.9944 1.0000                  NaN            0.8500  29.0606
 lowlight                    A. MediaPipe + r�gles    0.5344     0.5253  0.7156 0.6058 0.5880               0.9678           13.2793  10.5945
 lowlight C. Random Forest (indicateurs MediaPipe)    0.8378     0.8551  0.8133 0.8337 0.9159               0.9678           13.2793   3.4295
     blur     B. Random Forest (HOG, from scratch)    0.9978     0.9978  0.9978 0.9978 1.0000                  NaN            0.9015  29.0606
     blur                    A. MediaPipe + r�gles    0.5956     0.5664  0.8156 0.6685 0.6686               1.0000           13.6410  10.5945
     blur C. Random Forest (indicateurs MediaPipe)    0.8944     0.9025  0.8844 0.8934 0.9617               1.0000           13.6410   3.4295
    glare     B. Random Forest (HOG, from scratch)    0.9978     0.9956  1.0000 0.9978 0.9999                  NaN            0.9448  29.0606
    glare                    A. MediaPipe + r�gles    0.5467     0.5277  0.8889 0.6623 0.6407               0.9889           14.0330  10.5945
    glare C. Random Forest (indicateurs MediaPipe)    0.7311     0.6656  0.9289 0.7755 0.8647               0.9889           14.0330   3.4295