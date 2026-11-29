import { Application } from "@hotwired/stimulus"
import CommentsController from "./controllers/comments_controller.js"

// EasyMDE and CodeMirror vendor & widget JS dependencies
// ./vendor/easymde.js bundles EasyMDE + CodeMirror + show-hint + stex once and sets window.EasyMDE / window.CodeMirror
import marked from "../waggylabs/static/waggylabs/vendor/marked/marked.min.js"
import "./vendor/easymde.js"

if (typeof window !== "undefined") {
    window.marked = marked;
}

import "../waggylabs/static/waggylabs/js/widgets/markdown-mathjax.js"
import "../waggylabs/static/waggylabs/js/widgets/markdown-emoji.js"
import "../waggylabs/static/waggylabs/js/widgets/easymde-attach.js"
import "../waggylabs/static/waggylabs/js/widgets/markdown.js"
import "../waggylabs/static/waggylabs/js/widgets/easymde-hint.js"

const application = Application.start()
application.register("comments", CommentsController)

window.Stimulus = application


