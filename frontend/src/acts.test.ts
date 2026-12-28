import { expect, test } from "vitest";
import { actFor } from "./acts";

test.each([
  ["Bohemian Rhapsody", "Queen", "queen"],
  ["Queen – Somebody to Love (Official Video)", "", "queen"],
  ["Under Pressure", "Queen & David Bowie", "queen"],
  ["Love of My Life", "Queen Official", "queen"],
  ["03 Queen - Killer Queen", null, "queen"],
  ["Let It Be", "The Beatles", "beatles"],
  ["The Beatles Yesterday", "TheBeatlesVEVO", "beatles"],
  ["Michael_Jackson_-_Human_Nature", undefined, "jackson"],
  ["Rock with You", "michaeljacksonVEVO", "jackson"],
  ["Wish You Were Here (Remastered)", "Pink Floyd", "floyd"],
  ["Elvis Presley: Can't Help Falling in Love", null, "elvis"],
])("%s by %s has its own act", (title, artist, act) => { expect(actFor(title, artist)).toBe(act); });

test.each([["Dancing Queen", "ABBA"], ["Killer Queen", ""], ["U.N.I.T.Y.", "Queen Latifah"], ["No One Knows", "Queens of the Stone Age"], ["Suavemente", "Elvis Crespo"], ["One Last Cry", "BrianMcKnightVEVO"], ["", null]])(
  "%s by %s gets the glasses", (title, artist) => { expect(actFor(title, artist)).toBe("glasses"); });
