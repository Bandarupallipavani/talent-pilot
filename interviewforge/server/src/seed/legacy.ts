import type { QuestionInput } from "../bank/schema";
import { aptitude } from "./aptitude";
import { technicalMcq } from "./mcq";
import { codingQuestions } from "./coding";
import { hr, managerial, systemDesign, technicalInterview } from "./open";
import { coreExtra, verbal } from "./core_extra";
import { devMcq } from "./mcq_dev";
import { dataMcq } from "./mcq_data";
import { opsMcq } from "./mcq_ops";
import { roleDesign, roleInterview } from "./open_roles";
import { designScenarios, fullstackDesignScenarios, genaiDesignScenarios, mlDesignScenarios } from "./scenarios_design";
import { dlScenarios, fullstackScenarios, genaiScenarios, mlScenarios, nlpScenarios } from "./scenarios_interview";

/** Questions authored in TypeScript (the original curated bank), before option shuffling. */
export const LEGACY_QUESTIONS: QuestionInput[] = [
  ...aptitude,
  ...technicalMcq,
  ...codingQuestions.map(({ reference_python, ...q }) => q),
  ...systemDesign,
  ...technicalInterview,
  ...managerial,
  ...hr,
  ...verbal,
  ...coreExtra,
  ...devMcq,
  ...dataMcq,
  ...opsMcq,
  ...roleInterview,
  ...roleDesign,
  ...designScenarios,
  ...mlDesignScenarios,
  ...genaiDesignScenarios,
  ...fullstackDesignScenarios,
  ...mlScenarios,
  ...dlScenarios,
  ...nlpScenarios,
  ...genaiScenarios,
  ...fullstackScenarios,
];

export { codingQuestions };
