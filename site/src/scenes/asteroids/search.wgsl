// Shift and add on the graphics card. The site and `modules/asteroids/asteroids/gpu.py` run this same file.
// One pixel and one speed at a time: slide every photo to follow that speed, add them up, keep what stands out.

struct Job {
  width: u32,
  height: u32,
  photos: u32,
  speeds: u32,    // how many in this round
  room: u32,      // how many hits fit in the list
  noise: f32,     // of an empty photo after smoothing
  threshold: f32, // signal to noise of the whole night
  least: f32,     // and of each half of it
  star: vec4f,    // the shape of a star: its centre, then 1, 2 and 3 pixels away
}
struct Hit { x: u32, y: u32, speed: u32, snr: f32, first: f32, second: f32 }
struct Hits { count: atomic<u32>, list: array<Hit> }

@group(0) @binding(0) var<uniform> job: Job;
@group(0) @binding(1) var<storage, read> levels: array<u32>; // the photos as they are downloaded, 4 pixels per number
@group(0) @binding(2) var<storage, read_write> soft: array<f32>; // the same photos, smoothed
@group(0) @binding(3) var<storage, read> order: array<u32>; // the photos from the first to the last
@group(0) @binding(4) var<storage, read> shifts: array<vec2i>; // for each speed, how far to slide each photo of `order`
@group(0) @binding(5) var<storage, read_write> hits: Hits;

fn level(photo: u32, x: i32, y: i32) -> f32 {
  if (x < 0 || y < 0 || x >= i32(job.width) || y >= i32(job.height)) { return 0.0; }
  let i = (photo * job.height + u32(y)) * job.width + u32(x);
  return f32((levels[i / 4u] >> (8u * (i % 4u))) & 255u) - 128.0;
}

/** Each pixel gathers the light a star centred on it would spread around. */
@compute @workgroup_size(8, 8, 1)
fn soften(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= job.width || id.y >= job.height || id.z >= job.photos) { return; }
  var sum = 0.0;
  for (var j = -3; j <= 3; j++) {
    for (var i = -3; i <= 3; i++) {
      sum += job.star[abs(i)] * job.star[abs(j)] * level(id.z, i32(id.x) + i, i32(id.y) + j);
    }
  }
  soft[(id.z * job.height + id.y) * job.width + id.x] = sum / job.noise;
}

@compute @workgroup_size(8, 8, 1)
fn search(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= job.width || id.y >= job.height || id.z >= job.speeds) { return; }
  let size = vec2i(i32(job.width), i32(job.height));
  let middle = job.photos / 2u;
  var sum = vec2f(0.0); // first half of the night, second half
  var seen = vec2f(0.0);
  for (var k = 0u; k < job.photos; k++) {
    let at = vec2i(id.xy) + shifts[id.z * job.photos + k];
    if (any(at < vec2i(0)) || any(at >= size)) { continue; }
    let part = select(1u, 0u, k < middle);
    sum[part] += soft[(order[k] * job.height + u32(at.y)) * job.width + u32(at.x)];
    seen[part] += 1.0;
  }
  let snr = (sum.x + sum.y) / sqrt(max(seen.x + seen.y, 1e-9));
  let halves = sum / sqrt(max(seen, vec2f(1e-9)));
  if (snr > job.threshold && min(halves.x, halves.y) > job.least) {
    let n = atomicAdd(&hits.count, 1u);
    if (n < job.room) { hits.list[n] = Hit(id.x, id.y, id.z, snr, halves.x, halves.y); }
  }
}
