import { afterEach, expect, test, vi } from "vitest";
import { Singer } from "./singer";

/** As in a browser, only what was connected can be disconnected. */
const { way, context } = vi.hoisted(() => {
  class Way {
    to = new Set<unknown>();
    connect(other: unknown) { this.to.add(other); }
    disconnect(other?: unknown) { if (other !== undefined && !this.to.delete(other)) throw new Error("InvalidAccessError"); }
  }
  const way = () => new Way();
  return { way, context: {
    destination: {}, audioWorklet: { addModule: async () => undefined },
    createMediaStreamSource: () => { throw new Error("NotSupportedError"); }, // Firefox, when the microphone and the speakers do not have the same rate
  } };
});
const output = vi.hoisted(() => ({ recording: null as unknown, chords: null as unknown }));
vi.mock("./sound", () => ({ wake: () => undefined, catchUp: () => undefined, holdOutput: () => undefined, getOutput: () => ({ context, ...output }) }));

afterEach(() => { vi.unstubAllGlobals(); });

test("when the browser cannot listen, the microphone is let go and can be asked for again", async () => {
  Object.assign(output, { recording: way(), chords: way() });
  const track = { stop: vi.fn(), addEventListener: () => undefined };
  vi.stubGlobal("navigator", { languages: ["es"], mediaDevices: { getUserMedia: async () => ({ getTracks: () => [track], getAudioTracks: () => [track] }) } });
  vi.stubGlobal("fetch", async () => new Response(new ArrayBuffer(8)));
  vi.stubGlobal("AudioWorkletNode", function () { return Object.assign(way(), { port: { postMessage: () => undefined } }); });
  const singer = new Singer(() => undefined);
  await singer.start();
  expect(track.stop).toHaveBeenCalled();
  expect(singer.state).toBe("off");
  expect(singer.problem).not.toBe("");
});
