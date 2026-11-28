import { Application } from "@hotwired/stimulus"
import CommentsController from "./controllers/comments_controller.js"

// EasyMDE and CodeMirror vendor & widget JS dependencies
import marked from "../waggylabs/static/waggylabs/vendor/marked/marked.min.js"
import CodeMirror from "../waggylabs/static/waggylabs/vendor/codemirror/codemirror.min.js"
import EasyMDE from "../waggylabs/static/waggylabs/vendor/easymde/easymde.min.js"

if (typeof window !== "undefined") {
    window.CodeMirror = CodeMirror;
    window.EasyMDE = EasyMDE;
    window.marked = marked;
}

import "../waggylabs/static/waggylabs/vendor/codemirror/mode/stex/stex.js"
import "../waggylabs/static/waggylabs/vendor/codemirror/addon/hint/show-hint.js"
import "../waggylabs/static/waggylabs/js/widgets/markdown-mathjax.js"
import "../waggylabs/static/waggylabs/js/widgets/markdown-emoji.js"
import "../waggylabs/static/waggylabs/js/widgets/easymde-attach.js"
import "../waggylabs/static/waggylabs/js/widgets/markdown.js"
import "../waggylabs/static/waggylabs/js/widgets/easymde-hint.js"

const application = Application.start()
application.register("comments", CommentsController)

window.Stimulus = application


