// Look up the page elements once; "defer" guarantees they already exist.
const form = document.getElementById("grammar-form");
const inputText = document.getElementById("input-text");
const checkButton = document.getElementById("check-button");
const clearButton = document.getElementById("clear-button");
const message = document.getElementById("message");
const results = document.getElementById("results");

// Shown in the original sentence where a word is missing.
const INSERTION_MARKER = { text: "‸", tag: "span", className: "insertion-marker" };

// AbortController of the latest request, so Clear can cancel it.
let currentRequest = null;

/** Shows a status or error in the message area. An empty string clears it. */
function showMessage(text) {
  message.textContent = text;
}

/** Turns the waiting state on or off; disabling the button prevents double submits. */
function setLoading(isLoading) {
  checkButton.disabled = isLoading;
  showMessage(isLoading ? "Checking your text..." : "");
}

/** A failure whose message is written for the user, so it can be shown as it is. */
class UserError extends Error {}

/** Sends the POST request. Turns "no response at all" into a UserError. */
async function postText(text, signal) {
  try {
    return await fetch("/correct", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
      signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error; // Cancelled by Clear, not a failure.
    throw new UserError("Cannot reach the server. Is it running?");
  }
}

/** Parses the reply body. Returns null if it is not JSON. */
async function readJson(response) {
  try {
    return await response.json();
  } catch (error) {
    if (error instanceof SyntaxError) return null;
    throw error; // For example, an AbortError if Clear is pressed while reading.
  }
}

/**
 * Sends the text to the API and returns the list of sentence results.
 * Being async, it returns a Promise: the caller must await it to get the list.
 * Throws a UserError for each kind of failure, or an AbortError if cancelled.
 */
async function requestCorrection(text, signal) {
  const response = await postText(text, signal);
  const data = await readJson(response);
  // fetch() does not reject on 4xx or 5xx, so check the status ourselves.
  if (!response.ok) {
    throw new UserError(data?.error || `The server reported an error (${response.status}).`);
  }
  if (!Array.isArray(data?.results)) {
    throw new UserError("The server sent an unexpected reply.");
  }
  return data.results;
}

/**
 * Creates an element with the given text, adds it to parent and returns it.
 * textContent shows any HTML in the text as plain characters, so it cannot run (XSS).
 */
function addElement(parent, tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = className;
  parent.append(element);
  return element;
}

/**
 * Splits both sentences into pieces: { text } is unchanged, { text, tag } is highlighted.
 * Both are built from the same edits, so the highlights always match each other.
 */
function splitByEdits(result) {
  // Array.from splits by code point, as Python does; an emoji then counts as one.
  const characters = Array.from(result.original);
  const textBetween = (start, end) => characters.slice(start, end).join("");
  const original = [];
  const corrected = [];
  let position = 0;
  // Copy before sorting, because sort() changes the array it is called on.
  for (const edit of [...result.errors].sort((a, b) => a.start - b.start)) {
    const unchanged = { text: textBetween(position, edit.start) };
    const wrong = textBetween(edit.start, edit.end);
    original.push(unchanged, wrong ? { text: wrong, tag: "del" } : INSERTION_MARKER);
    corrected.push(unchanged, { text: edit.replacement, tag: "ins" });
    position = edit.end;
  }
  const rest = { text: textBetween(position) };
  original.push(rest);
  corrected.push(rest);
  return { original, corrected };
}

/** Returns highlighted pieces, or plain sentences if the edits do not produce "corrected". */
function getPieces(result) {
  const pieces = splitByEdits(result);
  const rebuilt = pieces.corrected.map((piece) => piece.text).join("");
  if (rebuilt === result.corrected) return pieces;
  console.warn("Edits do not match the corrected sentence:", result);
  return { original: [{ text: result.original }], corrected: [{ text: result.corrected }] };
}

/** Adds a labelled sentence block, used for both the original and the corrected text. */
function addSentence(parent, label, pieces, className) {
  const block = addElement(parent, "div", "", className);
  addElement(block, "h3", label);
  const paragraph = addElement(block, "p");
  for (const { text, tag, className: pieceClass } of pieces) {
    if (!text) continue; // A deletion leaves nothing to show in the corrected sentence.
    if (tag) addElement(paragraph, tag, text, pieceClass);
    else paragraph.append(text); // append() adds a string as plain text, never as HTML.
  }
}

/** Describes an edit in words: an insertion, a deletion or a replacement. */
function describeSuggestion(error) {
  // trim() because inserted and deleted text includes a neighbouring space.
  const wrong = error.original.trim();
  const right = error.replacement.trim();
  if (!wrong) return `Add "${right}"`;
  if (!right) return `Remove "${wrong}"`;
  return `Change "${wrong}" to "${right}"`;
}

/** Adds one error to the list: its wrong text, category, suggestion and explanation. */
function addErrorItem(list, error) {
  const item = addElement(list, "li");
  addElement(item, "p", `Error: ${error.original.trim() || "(missing word)"}`);
  addElement(item, "p", `Category: ${error.category}`);
  addElement(item, "p", `Suggestion: ${describeSuggestion(error)}`);
  addElement(item, "p", `Explanation: ${error.explanation}`);
}

/** Adds the card for one sentence: both versions, then its errors or "No errors found". */
function addCard(result, number) {
  const card = addElement(results, "article", "", "card");
  addElement(card, "h2", `Sentence ${number}`);
  const sentences = addElement(card, "div", "", "sentences");
  const pieces = getPieces(result);
  addSentence(sentences, "Original", pieces.original, "original");
  addSentence(sentences, "Corrected", pieces.corrected, "corrected");

  if (!result.has_error) {
    addElement(card, "p", "No errors found", "no-errors");
    return;
  }
  addElement(card, "h3", `Errors: ${result.error_category}`);
  const list = addElement(card, "ul", "", "errors");
  for (const error of result.errors) {
    addErrorItem(list, error);
  }
}

/** Replaces the results area with one card per sentence. */
function renderResults(sentenceResults) {
  results.replaceChildren();
  sentenceResults.forEach((result, index) => addCard(result, index + 1));
}

/** Returns the message to show for a failure. Empty if the user cancelled with Clear. */
function getErrorMessage(error) {
  if (error.name === "AbortError") return "";
  console.error(error); // Keep the technical details for developers.
  // Anything else is a bug or a malformed result, so its text would not help the user.
  return error instanceof UserError ? error.message : "Something went wrong. Please try again.";
}

/** Runs on form submit: stops the page reload, calls the API and shows the outcome. */
async function handleCheck(event) {
  // Must run before the first await, or the browser has already started the reload.
  event.preventDefault();
  results.replaceChildren();
  if (!inputText.value.trim()) {
    showMessage("Please enter some text to check.");
    inputText.focus();
    return;
  }
  setLoading(true);
  currentRequest = new AbortController();
  let errorText = "";
  try {
    renderResults(await requestCorrection(inputText.value, currentRequest.signal));
  } catch (error) {
    results.replaceChildren(); // Remove cards left half-built by a malformed result.
    errorText = getErrorMessage(error);
  } finally {
    // Runs on success and on failure, so the button can never stay disabled.
    setLoading(false);
  }
  showMessage(errorText);
}

/** Runs on Clear: cancels any waiting request, empties the page and refocuses the input. */
function handleClear() {
  currentRequest?.abort(); // ?. skips the call when nothing has been sent yet.
  inputText.value = "";
  results.replaceChildren();
  showMessage("");
  inputText.focus();
}

form.addEventListener("submit", handleCheck);
clearButton.addEventListener("click", handleClear);
