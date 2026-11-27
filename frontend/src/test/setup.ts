import "@testing-library/jest-dom/vitest"

import { cleanup } from "@testing-library/react"
import { afterEach } from "vitest"

afterEach(() => cleanup())

// jsdom ne fait pas de mise en page : défilement et observation de taille simulés.
Element.prototype.scrollTo = function scrollTo() {}
