import { createContext } from "react";

// Gives every nested comment access to the state and actions without prop drilling.
export const ThreadContext = createContext(null);
