// Tokoh Tara: minifig berbatik dan berpeci, dirakit dari part LDraw (CC BY, lihat /statis/ldraw/CATATAN.txt).
// Wajah digambar di kanvas supaya bisa berkedip dan menggerakkan mulut mengikuti suara.
import * as THREE from 'three';
import {LDrawLoader} from 'three/addons/loaders/LDrawLoader.js';
import {LDrawConditionalLineMaterial} from 'three/addons/materials/LDrawConditionalLineMaterial.js';

const PUSTAKA = '/statis/ldraw/';
const KUNING = 0xf2cd37, CELANA = 0x2b2622;

// Satuan LDraw (LDU), sumbu Y ke bawah. Posisi rakitan minifig standar.
const RAKITAN = {
  kepala: {part: '3626c.dat', pos: [0, -24, 0]},
  badan: {part: '973.dat', pos: [0, 0, 0]},
  lenganKiri: {part: '3819.dat', pos: [15.552, 9, 0], rotZ: 10},
  lenganKanan: {part: '3818.dat', pos: [-15.552, 9, 0], rotZ: -10},
  tanganKiri: {part: '3820.dat', pos: [23.871, 24.284, -10], rotX: 45},
  tanganKanan: {part: '3820.dat', pos: [-23.871, 24.284, -10], rotX: 45},
  pinggul: {part: '3815.dat', pos: [0, 32, 0]},
  kakiKanan: {part: '3816.dat', pos: [0, 44, 0]},
  kakiKiri: {part: '3817.dat', pos: [0, 44, 0]},
};

function batik() {
  // Motif kawung: empat kelopak lonjong mengelilingi titik, warna sogan.
  const k = document.createElement('canvas'); k.width = k.height = 256; const g = k.getContext('2d');
  g.fillStyle = '#5a3018'; g.fillRect(0, 0, 256, 256);
  const kelopak = (x, y, sudut) => {
    g.save(); g.translate(x, y); g.rotate(sudut);
    g.fillStyle = '#e9d3a6'; g.beginPath(); g.ellipse(0, -30, 17, 28, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#8a4a22'; g.beginPath(); g.ellipse(0, -30, 7, 15, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#3b1d0e'; g.beginPath(); g.arc(0, -30, 3, 0, Math.PI * 2); g.fill(); g.restore();
  };
  for (const [x, y] of [[64, 64], [192, 64], [64, 192], [192, 192], [0, 0], [256, 0], [0, 256], [256, 256], [128, 128]]) {
    if ((x + y) % 256 === 128 && !(x === 128 && y === 128)) continue;
    for (let i = 0; i < 4; i++) kelopak(x, y, Math.PI / 4 + i * Math.PI / 2);
    g.fillStyle = '#c8962e'; g.beginPath(); g.arc(x, y, 5, 0, Math.PI * 2); g.fill();
  }
  const t = new THREE.CanvasTexture(k); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function beriUV(objek, skala) {
  // Part LDraw tidak punya UV: proyeksikan posisi (x+z, y) supaya motif batik bisa ditempel.
  objek.traverse(o => {
    if (!o.isMesh) return; const p = o.geometry.attributes.position, uv = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) { uv[2 * i] = (p.getX(i) + p.getZ(i)) / skala; uv[2 * i + 1] = -p.getY(i) / skala; }
    o.geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  });
}

function warnai(objek, bahan) { objek.traverse(o => { if (o.isMesh) o.material = bahan; }); }

class Wajah {
  constructor() {
    this.k = document.createElement('canvas'); this.k.width = 512; this.k.height = 256; this.g = this.k.getContext('2d');
    this.tekstur = new THREE.CanvasTexture(this.k); this.tekstur.colorSpace = THREE.SRGBColorSpace; this.terakhir = ''; this.gambar(0, 0);
  }
  gambar(buka, kedip) {
    const kunci = `${Math.round(buka * 10)}|${Math.round(kedip * 4)}`; if (kunci === this.terakhir) return; this.terakhir = kunci;
    const g = this.g; g.clearRect(0, 0, 512, 256); g.fillStyle = '#211a16'; g.strokeStyle = '#211a16'; g.lineCap = 'round';
    // alis
    g.lineWidth = 7; for (const x of [206, 306]) { g.beginPath(); g.moveTo(x - 20, 70); g.quadraticCurveTo(x, 58, x + 20, 68); g.stroke(); }
    // mata
    for (const x of [206, 306]) {
      const tinggi = 17 * (1 - kedip) + 2;
      g.fillStyle = '#211a16'; g.beginPath(); g.ellipse(x, 104, 11, tinggi, 0, 0, Math.PI * 2); g.fill();
      if (kedip < 0.5) { g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 4, 98, 4, 0, Math.PI * 2); g.fill(); }
    }
    // pipi
    g.fillStyle = 'rgba(225,120,80,.25)'; for (const x of [172, 340]) { g.beginPath(); g.ellipse(x, 146, 20, 11, 0, 0, Math.PI * 2); g.fill(); }
    // mulut: senyum saat diam, terbuka mengikuti suara
    if (buka < 0.08) {
      g.lineWidth = 7; g.beginPath(); g.moveTo(222, 160); g.quadraticCurveTo(256, 188, 290, 160); g.stroke();
    } else {
      const h = 10 + buka * 34, w = 34 - buka * 6;
      g.fillStyle = '#3d1410'; g.beginPath(); g.moveTo(256 - w, 158); g.quadraticCurveTo(256, 158 + h * 2, 256 + w, 158);
      g.quadraticCurveTo(256, 158 + h * 0.15, 256 - w, 158); g.fill();
      g.fillStyle = '#d8655a'; g.beginPath(); g.ellipse(256, 158 + h * 0.75, w * 0.45, h * 0.28, 0, 0, Math.PI * 2); g.fill();
    }
    this.tekstur.needsUpdate = true;
  }
}

export async function buatTara(kanvas) {
  const renderer = new THREE.WebGLRenderer({canvas: kanvas, antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xfff6e8, 0x6b5a4c, 2.0));
  const lampu = new THREE.DirectionalLight(0xffffff, 2.2); lampu.position.set(40, 80, 120); scene.add(lampu);
  const kamera = new THREE.PerspectiveCamera(26, 1, 1, 2000);

  const loader = new LDrawLoader(); loader.setPartsLibraryPath(PUSTAKA);
  loader.setConditionalLineMaterial(LDrawConditionalLineMaterial); loader.smoothNormals = true;
  await loader.preloadMaterials(PUSTAKA + 'LDConfig.ldr');
  const part = {};
  await Promise.all(Object.entries(RAKITAN).map(async ([n, r]) => { part[n] = await loader.loadAsync(PUSTAKA + 'parts/' + r.part); }));

  const kain = new THREE.MeshStandardMaterial({map: batik(), roughness: 0.75});
  const kulit = new THREE.MeshStandardMaterial({color: KUNING, roughness: 0.35});
  const celana = new THREE.MeshStandardMaterial({color: CELANA, roughness: 0.6});
  for (const n of ['badan', 'lenganKiri', 'lenganKanan']) { beriUV(part[n], 22); warnai(part[n], kain); }
  for (const n of ['kepala', 'tanganKiri', 'tanganKanan']) warnai(part[n], kulit);
  for (const n of ['pinggul', 'kakiKanan', 'kakiKiri']) warnai(part[n], celana);
  // garis tepi gaya LDraw dibuat tipis dan gelap
  for (const p of Object.values(part)) p.traverse(o => { if (o.isLineSegments && !o.isConditionalLine) o.material = new THREE.LineBasicMaterial({color: 0x2b211a, transparent: true, opacity: 0.35}); });

  const akar = new THREE.Group(); akar.rotation.x = Math.PI; scene.add(akar); // LDraw: Y ke bawah
  const sendi = {};
  for (const [n, r] of Object.entries(RAKITAN)) {
    const s = new THREE.Group(); s.position.set(...r.pos);
    if (r.rotZ) s.rotation.z = THREE.MathUtils.degToRad(r.rotZ);
    if (r.rotX) s.rotation.x = THREE.MathUtils.degToRad(r.rotX);
    s.add(part[n]); sendi[n] = s;
  }
  for (const n of ['badan', 'kepala', 'pinggul', 'kakiKanan', 'kakiKiri', 'lenganKiri', 'lenganKanan']) akar.add(sendi[n]);
  // tangan ikut lengan: simpan posisi dunia lalu pindahkan ke dalam sendi lengan
  akar.updateMatrixWorld(true);
  for (const [tangan, lengan] of [['tanganKiri', 'lenganKiri'], ['tanganKanan', 'lenganKanan']]) {
    akar.add(sendi[tangan]); akar.updateMatrixWorld(true); sendi[lengan].attach(sendi[tangan]);
  }

  // wajah & peci menempel di kepala (dalam koordinat Y ke atas)
  const kotakKepala = new THREE.Box3().setFromObject(part.kepala);
  const ukuran = kotakKepala.getSize(new THREE.Vector3()), r = ukuran.x / 2;
  // "tegak" membatalkan pembalikan sumbu LDraw: di dalamnya Y ke atas, depan = +Z
  const tegak = new THREE.Group(); tegak.rotation.x = Math.PI; sendi.kepala.add(tegak);
  const yDasar = kotakKepala.min.y - sendi.kepala.getWorldPosition(new THREE.Vector3()).y; // dasar kepala
  const wajah = new Wajah();
  const kulitMuka = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.004, r * 1.004, ukuran.y * 0.62, 48, 1, true, -Math.PI / 2, Math.PI),
    new THREE.MeshStandardMaterial({map: wajah.tekstur, transparent: true, roughness: 0.4, polygonOffset: true, polygonOffsetFactor: -2}));
  kulitMuka.position.y = yDasar + ukuran.y * 0.40; tegak.add(kulitMuka);
  const tinggiPeci = ukuran.y * 0.46;
  const bahanPeci = new THREE.MeshStandardMaterial({color: 0x161312, roughness: 0.95});
  const peci = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.04, r * 1.1, tinggiPeci, 48), bahanPeci);
  peci.scale.z = 0.97; peci.position.y = yDasar + ukuran.y * 0.64 + tinggiPeci / 2; tegak.add(peci);
  const tutup = new THREE.Mesh(new THREE.CircleGeometry(r * 1.04, 48), bahanPeci);
  tutup.rotation.x = -Math.PI / 2; tutup.scale.y = 0.97; tutup.position.y = peci.position.y + tinggiPeci / 2; tegak.add(tutup);

  // kamera: seluruh badan
  const kotak = new THREE.Box3().setFromObject(akar), tengah = kotak.getCenter(new THREE.Vector3()), tinggi = kotak.max.y - kotak.min.y;
  kamera.position.set(tengah.x, tengah.y, tinggi * 2.7); kamera.lookAt(tengah.x, tengah.y, 0);

  let analis = null, data = null, buka = 0, waktu = 0, kedip = 2.5;
  const jam = new THREE.Clock(); let jalan = true;
  function putar() {
    if (!jalan) return; requestAnimationFrame(putar);
    const dt = Math.min(jam.getDelta(), 0.1); waktu += dt;
    const w = kanvas.clientWidth, h = kanvas.clientHeight;
    if (kanvas.width !== Math.floor(w * renderer.getPixelRatio()) || kanvas.height !== Math.floor(h * renderer.getPixelRatio())) {
      renderer.setSize(w, h, false); kamera.aspect = w / h; kamera.updateProjectionMatrix();
    }
    let target = 0;
    if (analis) {
      analis.getFloatTimeDomainData(data); let s = 0; for (const v of data) s += v * v;
      target = Math.min(1, Math.sqrt(s / data.length) * 8);
    }
    buka += (target - buka) * Math.min(1, dt * 18);
    kedip -= dt; let k = 0; if (kedip < 0.14 && kedip > 0) k = 1 - Math.abs(kedip - 0.07) / 0.07; if (kedip <= 0) kedip = 2.5 + Math.random() * 3;
    wajah.gambar(buka, k);
    // gerak diam & saat bicara
    const bicara = analis ? 1 : 0;
    sendi.kepala.rotation.y = Math.sin(waktu * 0.6) * 0.18 + bicara * Math.sin(waktu * 2.3) * 0.08;
    sendi.lenganKanan.rotation.x = -bicara * (0.35 + Math.sin(waktu * 2.1) * 0.25);
    sendi.lenganKiri.rotation.x = Math.sin(waktu * 0.9) * 0.05;
    akar.position.y = Math.sin(waktu * 1.6) * 0.4;
    renderer.render(scene, kamera);
  }
  putar();
  return {
    bicara(a) { analis = a; data = a ? new Float32Array(a.fftSize) : null; },
    hentikan() { jalan = false; renderer.dispose(); },
  };
}
