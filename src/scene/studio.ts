import {
  BackSide,
  Color,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  PMREMGenerator,
  Scene,
  ShaderMaterial,
  SphereGeometry,
  type Texture,
  type WebGLRenderer,
} from 'three';

/** A photographer's studio, seen only in reflections: a pale room with big soft lamps hung around it. */
export function studioReflections(renderer: WebGLRenderer): Texture {
  const room = new Scene();
  const walls = new Mesh(
    new SphereGeometry(10, 24, 16),
    new ShaderMaterial({
      side: BackSide,
      vertexShader: 'varying float h; void main() { h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying float h; void main() {
        vec3 floorTint = vec3(0.36, 0.31, 0.30), wall = vec3(0.60, 0.61, 0.66), top = vec3(0.98, 0.99, 1.04);
        gl_FragColor = vec4(h < 0.0 ? mix(wall, floorTint, smoothstep(0.0, -0.5, h)) : mix(wall, top, smoothstep(0.0, 0.8, h)), 1.0);
      }`,
    }),
  );
  room.add(walls);
  const lamps: [x: number, y: number, z: number, w: number, h: number, power: number][] = [
    [-5, 6, 4.5, 4.5, 3.2, 9], // The window every eye has in it.
    [6, 4, 2, 2.2, 5, 4],
    [0, 7, -5, 7, 1.6, 6],
    [-7, 1.5, -2, 1.5, 4, 2.4],
  ];
  for (const [x, y, z, w, h, power] of lamps) {
    const lamp = new Mesh(new PlaneGeometry(w, h), new MeshBasicMaterial({ color: new Color(power, power, power * 0.97) }));
    lamp.position.set(x, y, z);
    lamp.lookAt(0, 0, 0);
    room.add(lamp);
  }
  const maker = new PMREMGenerator(renderer);
  const { texture } = maker.fromScene(room, 0.03);
  maker.dispose();
  room.traverse((thing) => {
    if (!(thing instanceof Mesh)) return;
    (thing.geometry as PlaneGeometry).dispose();
    (thing.material as MeshBasicMaterial).dispose();
  });
  return texture;
}
