import { Router } from "express";
import { h, notFound } from "../lib/http";
import { requireAuth } from "../lib/auth";
import { learnIndex, lessonFor } from "../services/learn";

/** Lessons per topic, with the signed-in student's weak topics and subtopics highlighted. */
export const learn = Router();
learn.use(requireAuth);

learn.get(
  "/learn",
  h(async (req) => learnIndex(req.user!.id)),
);

learn.get(
  "/learn/:slug",
  h(async (req) => {
    const r = await lessonFor(req.user!.id, String(req.params.slug));
    if (!r) throw notFound("There's no lesson for that topic yet.");
    return r;
  }),
);
