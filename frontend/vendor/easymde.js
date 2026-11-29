import CodeMirror from "codemirror"
import "codemirror/addon/hint/show-hint"
import "codemirror/mode/stex/stex"
import EasyMDE from "easymde"

if (typeof window !== "undefined") {
  window.EasyMDE = EasyMDE
  if (!window.CodeMirror) {
    window.CodeMirror = CodeMirror
  }
}

export default EasyMDE
