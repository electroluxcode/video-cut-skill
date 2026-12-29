// Also read by the CLI. Only listed values can reach the renderer or a copied command.
const CONTROLS = {
  "motion-gain": {"for":["cam"],"min":0,"max":14,"step":0.05,"unit":"×"},
  "mix": {"for":["fx"],"min":0,"max":100,"step":1,"unit":"%","value":100},
  "transition-seconds": {"for":["trans"],"min":0.15,"max":1.8,"step":0.05,"unit":" s","value":0.95},
  "center-x": {"for":["trans/irisOpen","trans/inkBlob"],"min":5,"max":95,"step":1,"unit":"%"},
  "center-y": {"for":["trans/irisOpen","trans/inkBlob"],"min":5,"max":95,"step":1,"unit":"%"},
  "text-scale": {"for":["text"],"min":50,"max":150,"step":1,"unit":"%","value":100},
  "text-color": {"for":["text"],"type":"color","value":"f4d21f"}
};
