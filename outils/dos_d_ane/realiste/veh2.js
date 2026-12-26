// Voitures de tous les jours (sans marque). Physique seulement ; la forme est dans cars.py
const P = (o) => Object.assign({ stiff: 30, damp: 2.6, rest: 0.25, conY: -0.15 }, o);
const VEH = [
 P({ id:'citadine', speed:21, mass:1050, half:[0.82,0.4,1.85], wr:0.3, ww:0.19, axF:1.2, axR:-1.2, track:0.71, conY:-0.18, rest:0.24,
   boxes:[{part:'pcav',s:[1.6,0.3,0.15],p:[0,-0.1,1.84]},{part:'retro',s:[0.08,0.12,0.2],p:[-0.9,0.42,0.6]}],
   events:[ {bump:24,wheel:0}, {bump:24,part:'pcav'}, {bump:27,part:'retro'}, {bump:27,roll:2.0,yaw:1.1} ] }),
 P({ id:'berline', speed:23, mass:1450, half:[0.9,0.36,2.35], wr:0.32, ww:0.22, axF:1.45, axR:-1.3, track:0.78, conY:-0.14, rest:0.2, stiff:45, damp:3.5,
   boxes:[{part:'pcav',s:[1.76,0.3,0.15],p:[0,-0.08,2.34]},{part:'parr',s:[1.76,0.3,0.15],p:[0,-0.05,-2.34]}],
   events:[ {bump:30,part:'pcav'}, {bump:41,part:'parr'}, {bump:44,wheel:3}, {bump:45,wheel:1}, {bump:45,pitch:-2.4,roll:1.0} ] }),
 P({ id:'monospace', speed:21, mass:1700, half:[0.9,0.55,2.25], wr:0.33, ww:0.22, axF:1.45, axR:-1.33, track:0.78, conY:-0.3, rest:0.26, stiff:26,
   boxes:[{part:'pcav',s:[1.76,0.32,0.15],p:[0,-0.25,2.24]},{part:'retro',s:[0.08,0.13,0.22],p:[0.98,0.4,0.85]}],
   events:[ {bump:52,part:'retro'}, {bump:60,wheel:2}, {bump:60,part:'pcav'}, {bump:61,roll:-1.5,yaw:0.6} ] }),
 P({ id:'fourgon', speed:20, mass:2600, half:[1.0,1.0,2.7], wr:0.36, ww:0.23, axF:1.85, axR:-1.55, track:0.86, conY:-0.8, rest:0.3, stiff:24, damp:2.3,
   boxes:[{part:'pcav',s:[1.96,0.35,0.15],p:[0,-0.75,2.7]},{part:'porte',s:[0.05,1.0,0.9],p:[-1.01,0.1,-0.6]}],
   events:[ {bump:63,part:'pcav'}, {bump:76,part:'porte'}, {bump:79,wheel:3}, {bump:79,roll:-1.7} ] }),
 P({ id:'suv', speed:22, mass:1900, half:[0.92,0.5,2.3], wr:0.37, ww:0.24, axF:1.4, axR:-1.3, track:0.8, conY:-0.3, rest:0.3, stiff:26, damp:2.5,
   boxes:[{part:'pcav',s:[1.8,0.35,0.15],p:[0,-0.25,2.29]},{part:'parr',s:[1.8,0.3,0.15],p:[0,-0.2,-2.29]}],
   events:[ {bump:71,part:'parr'}, {bump:94,part:'pcav'}, {bump:97,wheel:0}, {bump:97,roll:1.4,yaw:-0.6} ] }),
 P({ id:'gros4x4', speed:22, mass:2400, half:[0.97,0.55,2.4], wr:0.45, ww:0.3, axF:1.45, axR:-1.4, track:0.84, conY:-0.2, rest:0.5, stiff:15, damp:2.0,
   boxes:[], events:[] }),
];
const BUMPS = { n:100, z0:20, dz:2.6, r:0.42, y:-0.27, w:3.6 };
if (typeof module !== 'undefined') module.exports = { VEH, BUMPS };
