// Also read by the CLI. Only listed values can reach the renderer or a copied command.
const CONTROLS = {
  "motion-gain": {"for":["cam"],"min":0,"max":14,"step":0.05,"unit":"×"},
  "mix": {"for":["fx"],"min":0,"max":100,"step":1,"unit":"%","value":100},
  "transition-seconds": {"for":["trans"],"min":0.15,"max":1.8,"step":0.05,"unit":" s","value":0.95},
  "center-x": {"for":["trans/irisOpen","trans/inkBlob"],"min":5,"max":95,"step":1,"unit":"%"},
  "center-y": {"for":["trans/irisOpen","trans/inkBlob"],"min":5,"max":95,"step":1,"unit":"%"},
  "text-scale": {"for":["text"],"min":50,"max":150,"step":1,"unit":"%","value":100},
  "text-color": {"for":["text"],"type":"color","value":"f4d21f"},
  "seed": {"for":["cam","text","trans","fx"],"min":0,"max":4294967295,"step":1,"unit":""},
  "in-seconds": {"for":["layout","decor","treat","bg","enter"],"min":0.01,"max":2,"step":0.01,"unit":" s","except":["enter/cut"]},
  "out-seconds": {"for":["exit"],"min":0.01,"max":2,"step":0.01,"unit":" s","except":["exit/cut"]},
  "tracking": {"for":["enter","exit","hold","treat","bg","decor"],"min":0,"max":0.5,"step":0.005,"unit":" em"},
  "stagger": {"for":["text"],"capability":"staggered","min":0,"max":0.3,"step":0.005,"unit":" s"},
  "motion": {"for":["cam","text"],"min":0,"max":1,"step":0.01,"unit":"","except":["cam/kenBurns"]},
  "glitch": {"for":["text"],"min":0,"max":1,"step":0.01,"unit":""},
  "decoration": {"for":["text"],"min":0,"max":1,"step":0.01,"unit":""},
  "chroma": {"for":["text"],"min":0,"max":1,"step":0.01,"unit":""},
  "fx-start": {"for":["fx"],"min":0,"max":10,"step":0.01,"unit":" s"},
  "fx-duration": {"for":["fx"],"min":0.01,"max":10,"step":0.01,"unit":" s"},
  "fx-amp": {"for":["fx"],"min":0.1,"max":3,"step":0.01,"unit":"×","capability":"amplitudes"}
};
