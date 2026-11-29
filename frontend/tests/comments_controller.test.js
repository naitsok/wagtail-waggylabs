import { describe, it, expect, beforeEach, afterEach, vi } from "vitest"
import { Application } from "@hotwired/stimulus"

vi.mock("../../waggylabs/static/waggylabs/js/widgets/easymde-attach.js", () => ({
  easymdeAttach: vi.fn(),
}))

import { easymdeAttach } from "../../waggylabs/static/waggylabs/js/widgets/easymde-attach.js"
import CommentsController from "../controllers/comments_controller.js"

const BASE_HTML = `
  <div data-controller="comments"
       data-comments-post-id-value="42"
       data-comments-post-url-value="/comments/post/42/"
       data-comments-refresh-url-value="/simple-captcha/refresh/">
    <div data-comments-target="list">
      <div id="comment-1">
        <button id="reply-btn-1" data-action="click->comments#toggleReplyForm" data-comment-id="1">Reply</button>
        <div id="reply-form-container-1"></div>
        <div id="replies-list-1"></div>
      </div>
      <div id="comment-2">
        <button id="reply-btn-2" data-action="click->comments#toggleReplyForm" data-comment-id="2">Reply</button>
        <div id="reply-form-container-2"></div>
        <div id="replies-list-2"></div>
      </div>
    </div>

    <div data-comments-target="errorBox" class="d-none"></div>
    <div data-comments-target="noticeBox" class="d-none"></div>

    <form id="main-comment-form" data-comments-target="form" data-action="submit->comments#submit">
      <input type="hidden" name="parent_id" data-comments-target="parentId" value="">
      <input type="text" name="author_name" data-comments-target="authorName" value="Alice">
      <input type="email" name="author_email" data-comments-target="authorEmail" value="alice@example.com">
      <textarea id="main-comment-textarea" name="content" data-comments-target="input">Hello world</textarea>
      <input type="hidden" name="captcha_0" data-comments-target="captchaKey" value="old-key">
      <img class="captcha-img" data-comments-target="captchaImg" src="/captcha/old.png">
      <input type="text" name="captcha_1" data-comments-target="captchaInput" value="1234">
      <button id="refresh-btn" type="button" data-action="click->comments#refreshCaptcha">Refresh</button>
      <button type="submit">Post</button>
    </form>

    <template id="comment-form-template">
      <form class="reply-form" data-action="submit->comments#submit">
        <div data-comments-target="errorBox" class="d-none"></div>
        <div data-comments-target="noticeBox" class="d-none"></div>
        <input type="hidden" name="parent_id" data-comments-target="parentId" value="">
        <textarea name="content" data-comments-target="input"></textarea>
        <input type="hidden" name="captcha_0" value="old-key">
        <img class="captcha-img" src="/captcha/old.png">
        <input type="text" name="captcha_1" data-comments-target="captchaInput" value="">
        <button class="cancel-btn" type="button" data-action="click->comments#cancelReply">Cancel</button>
        <button type="submit">Reply</button>
      </form>
    </template>
  </div>
`

function flushPromises() {
  return new Promise((resolve) =>
    setTimeout(() => requestAnimationFrame(() => resolve()), 0)
  )
}

describe("CommentsController", () => {
  let application

  beforeEach(async () => {
    vi.clearAllMocks()
    document.body.innerHTML = BASE_HTML
    global.fetch = vi.fn()
    window.MathJax = { typesetPromise: vi.fn() }

    application = Application.start()
    application.register("comments", CommentsController)
    await flushPromises()
  })

  afterEach(() => {
    application.stop()
    document.body.innerHTML = ""
    delete window.MathJax
  })

  it("initializes EasyMDE on the main textarea on connect", () => {
    expect(easymdeAttach).toHaveBeenCalledWith(
      "main-comment-textarea",
      true,
      "120px",
      "300px",
      true,
      expect.any(String),
      false
    )
  })

  it("toggles reply form open and closed, and closes previous form when opening another", () => {
    const btn1 = document.getElementById("reply-btn-1")
    const btn2 = document.getElementById("reply-btn-2")
    const container1 = document.getElementById("reply-form-container-1")
    const container2 = document.getElementById("reply-form-container-2")

    // Open reply form for comment 1
    btn1.click()
    const form1 = container1.querySelector("form")
    expect(form1).not.toBeNull()
    expect(form1.querySelector('[data-comments-target="parentId"]').value).toBe("1")
    expect(form1.querySelector("textarea").id).toBe("reply-textarea-1")
    expect(easymdeAttach).toHaveBeenCalledWith(
      "reply-textarea-1",
      true,
      "100px",
      "250px",
      true,
      expect.any(String),
      false
    )

    // Attach mock easyMDE to verify cleanup
    const toTextArea = vi.fn()
    form1.querySelector("textarea").easyMDE = { toTextArea }

    // Open reply form for comment 2 -> closes comment 1's form first
    btn2.click()
    expect(toTextArea).toHaveBeenCalledTimes(1)
    expect(container1.innerHTML).toBe("")
    expect(container2.querySelector("form")).not.toBeNull()

    // Clicking reply on comment 2 again toggles it off
    btn2.click()
    expect(container2.innerHTML).toBe("")
  })

  it("closes active reply form on cancelReply", async () => {
    document.getElementById("reply-btn-1").click()
    await flushPromises()
    const container1 = document.getElementById("reply-form-container-1")
    expect(container1.querySelector("form")).not.toBeNull()

    container1.querySelector(".cancel-btn").click()
    expect(container1.innerHTML).toBe("")
  })

  it("submits a top-level comment, appends HTML, scrolls to it, clears inputs, refreshes captcha, and typesets MathJax", async () => {
    const scrollIntoViewMock = vi.fn()
    Element.prototype.scrollIntoView = scrollIntoViewMock

    global.fetch.mockResolvedValue({
      ok: true,
      json: async () => ({
        success: true,
        html: '<div id="comment-99">Hello world</div>',
        is_pending_moderation: false,
        new_captcha: { key: "new-key", image_url: "/captcha/new.png" },
      }),
    })

    const form = document.getElementById("main-comment-form")
    form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flushPromises()

    expect(global.fetch).toHaveBeenCalledWith(
      "/comments/post/42/",
      expect.objectContaining({
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
      })
    )
    expect(document.getElementById("comment-99")).not.toBeNull()
    expect(scrollIntoViewMock).toHaveBeenCalledWith({ behavior: "smooth", block: "center" })
    expect(document.getElementById("main-comment-textarea").value).toBe("")
    expect(form.querySelector('[data-comments-target="captchaInput"]').value).toBe("")
    expect(form.querySelector('input[name="captcha_0"]').value).toBe("new-key")
    expect(form.querySelector(".captcha-img").getAttribute("src")).toBe("/captcha/new.png")
    expect(window.MathJax.typesetPromise).toHaveBeenCalledTimes(1)
  })

  it("submits a reply comment into the parent's replies list and closes the reply form", async () => {
    global.fetch.mockResolvedValue({
      ok: true,
      json: async () => ({
        success: true,
        html: '<div id="comment-100">My reply</div>',
        is_pending_moderation: true,
        message: "Awaiting moderation",
        new_captcha: { key: "k2", image_url: "/captcha/k2.png" },
      }),
    })

    document.getElementById("reply-btn-1").click()
    await flushPromises()
    const container1 = document.getElementById("reply-form-container-1")
    const replyForm = container1.querySelector("form")
    replyForm.querySelector("textarea").value = "My reply"

    replyForm.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flushPromises()

    expect(document.getElementById("replies-list-1").innerHTML).toContain("My reply")
    expect(container1.innerHTML).toBe("")
  })

  it("displays validation errors and updates captcha on failed submission", async () => {
    global.fetch.mockResolvedValue({
      ok: false,
      json: async () => ({
        success: false,
        errors: ["Invalid captcha", "Email is required"],
        captcha: { key: "retry-key", image_url: "/captcha/retry.png" },
      }),
    })

    const form = document.getElementById("main-comment-form")
    form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flushPromises()

    const errorBox = document.querySelector('[data-comments-target="errorBox"]')
    expect(errorBox.classList.contains("d-none")).toBe(false)
    expect(errorBox.innerHTML).toBe("Invalid captcha<br>Email is required")
    expect(form.querySelector('input[name="captcha_0"]').value).toBe("retry-key")
    expect(form.querySelector(".captcha-img").getAttribute("src")).toBe("/captcha/retry.png")
  })

  it("displays a network error message when fetch rejects", async () => {
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {})
    global.fetch.mockRejectedValue(new Error("Offline"))

    const form = document.getElementById("main-comment-form")
    form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flushPromises()

    const errorBox = document.querySelector('[data-comments-target="errorBox"]')
    expect(errorBox.classList.contains("d-none")).toBe(false)
    expect(errorBox.textContent).toBe("Network error. Please try again.")
    consoleSpy.mockRestore()
  })

  it("refreshes captcha image and key on refreshCaptcha click", async () => {
    global.fetch.mockResolvedValue({
      ok: true,
      json: async () => ({
        key: "refreshed-key",
        image_url: "/captcha/refreshed.png",
      }),
    })

    document.getElementById("refresh-btn").click()
    await flushPromises()

    expect(global.fetch).toHaveBeenCalledWith("/simple-captcha/refresh/", {
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
    const form = document.getElementById("main-comment-form")
    expect(form.querySelector('input[name="captcha_0"]').value).toBe("refreshed-key")
    expect(form.querySelector(".captcha-img").getAttribute("src")).toBe("/captcha/refreshed.png")
  })
})
