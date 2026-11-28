import { Controller } from "@hotwired/stimulus"
import { easymdeAttach } from "../../waggylabs/static/waggylabs/js/widgets/easymde-attach.js"

export default class extends Controller {
  static targets = [
    "list",
    "form",
    "input",
    "authorName",
    "authorEmail",
    "parentId",
    "captchaKey",
    "captchaImg",
    "captchaInput",
    "errorBox",
    "noticeBox",
    "replyContainer"
  ]

  static values = {
    postId: Number,
    postUrl: String,
    refreshUrl: String
  }

  connect() {
    this.activeReplyForm = null
    this.initMainEasyMDE()
  }

  initMainEasyMDE() {
    const mainTextarea = document.getElementById("main-comment-textarea")
    if (mainTextarea && typeof easymdeAttach === "function" && !mainTextarea.easyMDE) {
      easymdeAttach(
        "main-comment-textarea",
        true,
        "120px",
        "300px",
        true,
        "bold,italic,strikethrough,heading,|,unordered-list,ordered-list,link,|,code,subscript,superscript,equation,matrix,align,|,preview",
        false
      )
    }
  }

  toggleReplyForm(event) {
    event.preventDefault()
    const commentId = event.currentTarget.dataset.commentId
    const replyTargetContainer = document.getElementById(`reply-form-container-${commentId}`)
    
    if (!replyTargetContainer) return

    // If clicking reply on the same comment that currently has an open form, toggle off
    if (this.activeReplyForm && this.activeReplyForm === replyTargetContainer) {
      this.closeActiveReplyForm()
      return
    }

    // Close any previous reply form
    this.closeActiveReplyForm()

    // Clone template or render inline reply form
    const template = document.getElementById("comment-form-template")
    if (!template) return

    const clone = template.content.cloneNode(true)
    const form = clone.querySelector("form")
    
    // Set parent_id hidden value
    const parentInput = form.querySelector('[data-comments-target="parentId"]')
    if (parentInput) {
      parentInput.value = commentId
    }

    const replyTextarea = form.querySelector("textarea")
    const replyId = `reply-textarea-${commentId}`
    if (replyTextarea) {
      replyTextarea.id = replyId
    }

    replyTargetContainer.appendChild(clone)
    this.activeReplyForm = replyTargetContainer

    // Attach EasyMDE to the reply textarea
    if (replyTextarea && typeof easymdeAttach === "function") {
      easymdeAttach(
        replyId,
        true,
        "100px",
        "250px",
        true,
        "bold,italic,strikethrough,|,link,code,equation,|,preview",
        false
      )
    }
  }

  cancelReply(event) {
    event.preventDefault()
    this.closeActiveReplyForm()
  }

  closeActiveReplyForm() {
    if (this.activeReplyForm) {
      const activeTextarea = this.activeReplyForm.querySelector("textarea")
      if (activeTextarea && activeTextarea.easyMDE) {
        activeTextarea.easyMDE.toTextArea()
      }
      this.activeReplyForm.innerHTML = ""
      this.activeReplyForm = null
    }
  }

  async submit(event) {
    event.preventDefault()
    const form = event.currentTarget

    const textarea = form.querySelector("textarea")
    if (textarea && textarea.easyMDE) {
      textarea.value = textarea.easyMDE.value()
    }

    const formData = new FormData(form)
    const errorBox = form.querySelector('[data-comments-target="errorBox"]') || this.errorBoxTarget
    const noticeBox = form.querySelector('[data-comments-target="noticeBox"]') || this.noticeBoxTarget

    if (errorBox) errorBox.classList.add("d-none")
    if (noticeBox) noticeBox.classList.add("d-none")

    const postUrl = this.hasPostUrlValue ? this.postUrlValue : `/comments/post/${this.postIdValue}/`

    try {
      const response = await fetch(postUrl, {
        method: "POST",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
        },
        body: formData
      })

      const data = await response.json()

      if (!response.ok || !data.success) {
        // Show error message
        if (errorBox) {
          errorBox.innerHTML = data.errors ? data.errors.join("<br>") : (data.error || "An error occurred while posting your comment.")
          errorBox.classList.remove("d-none")
        }

        // Refresh captcha if new key/img returned
        this.updateCaptcha(form, data.captcha)
        return
      }

      // Success
      let newComment = null
      if (data.html) {
        const parentId = formData.get("parent_id")
        let targetList = this.listTarget
        if (parentId && parentId !== "") {
          const repliesList = document.getElementById(`replies-list-${parentId}`)
          if (repliesList) {
            targetList = repliesList
          }
          this.closeActiveReplyForm()
        }
        targetList.insertAdjacentHTML("beforeend", data.html)
        newComment = targetList.lastElementChild
      }

      // Show notice if moderated
      if (data.is_pending_moderation) {
        if (noticeBox) {
          noticeBox.textContent = data.message || "Your comment is awaiting moderation and will disappear on page reload until approved."
          noticeBox.classList.remove("d-none")
        }
      }

      // Clear textarea and captcha input
      if (textarea && textarea.easyMDE) {
        textarea.easyMDE.value("")
      } else if (textarea) {
        textarea.value = ""
      }

      const captchaInput = form.querySelector('[data-comments-target="captchaInput"]')
      if (captchaInput) captchaInput.value = ""

      // Refresh captcha for next comment
      this.updateCaptcha(form, data.new_captcha)

      // Re-typeset MathJax equations if present, then scroll to the new comment
      const scrollToNewComment = () => {
        if (newComment && typeof newComment.scrollIntoView === "function") {
          requestAnimationFrame(() => {
            newComment.scrollIntoView({ behavior: "smooth", block: "center" })
          })
        }
      }

      if (window.MathJax && typeof window.MathJax.typesetPromise === "function") {
        await window.MathJax.typesetPromise()
      }
      scrollToNewComment()

    } catch (err) {
      console.error("Comment submission error:", err)
      if (errorBox) {
        errorBox.textContent = "Network error. Please try again."
        errorBox.classList.remove("d-none")
      }
    }
  }

  async refreshCaptcha(event) {
    if (event) event.preventDefault()
    const button = event ? event.currentTarget : null
    const form = button ? button.closest("form") : this.element.querySelector("form")
    const refreshUrl = this.hasRefreshUrlValue ? this.refreshUrlValue : "/simple-captcha/refresh/"
    
    try {
      const response = await fetch(refreshUrl, {
        headers: { "X-Requested-With": "XMLHttpRequest" }
      })
      const data = await response.json()
      this.updateCaptcha(form, data)
    } catch (err) {
      console.error("Failed to refresh captcha:", err)
    }
  }

  updateCaptcha(form, captchaData) {
    if (!captchaData) return
    const keyInput = form ? form.querySelector('input[name="captcha_0"]') : null
    const imgEl = form ? form.querySelector('.captcha-img') : null

    if (keyInput && captchaData.key) {
      keyInput.value = captchaData.key
    }
    if (imgEl && captchaData.image_url) {
      imgEl.src = captchaData.image_url
    }
  }
}
