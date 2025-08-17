import os
from flask import Flask, request, abort, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import random

from models import setup_db, Question, Category

QUESTIONS_PER_PAGE = 10
BASE_URL = '/api/v1.0'

def create_app(test_config=None):
  app = Flask(__name__)
  setup_db(app)
  
  # Allow all origins for CORS
  CORS(app)

  @app.after_request
  def after_request(response):
      response.headers.add("Access-Control-Allow-Headers", "Content-Type,Authorization,true")
      response.headers.add("Access-Control-Allow-Methods", "GET,PUT,POST,DELETE,OPTIONS")
      return response

  def get_category_dict_list():
    categories = Category.query.order_by(Category.id).all()
    categoryList = [category.format() for category in categories]
    categoryDict = {item["id"]: item["type"] for item in categoryList}
    return categoryDict, categoryList

  @app.route(BASE_URL + "/categories")
  def get_categories():
    categoryDict, categoryList = get_category_dict_list()
    if not categoryList:
      abort(404)
    return jsonify({
      "success": True,
      "categories": categoryDict,
    })

  def paginate_questions(request, selection):
    page = request.args.get("page", 1, type=int)
    start = (page - 1) * QUESTIONS_PER_PAGE
    end = start + QUESTIONS_PER_PAGE
    questions = [question.format() for question in selection]
    return [questions[start:end], len(Question.query.all())]

  @app.route(BASE_URL + "/questions")
  def retrieve_questions():
    selection = Question.query.order_by(Question.id).all()
    current_questions, total_questions = paginate_questions(request, selection)

    if not current_questions:
      abort(404)

    categoryDict, _ = get_category_dict_list()
    return jsonify({
        "success": True,
        "questions": current_questions,
        "total_questions": total_questions,
        "current_category": "Science",
        "categories": categoryDict
    })

  @app.route(BASE_URL + "/questions/<int:question_id>", methods=["DELETE"])
  def delete_question(question_id):
    try:
      question = Question.query.filter(Question.id == question_id).one_or_none()
      if question is None:
        abort(404)

      question.delete()
      selection = Question.query.order_by(Question.id).all()
      current_questions, total_questions = paginate_questions(request, selection)

      return jsonify({
          "success": True,
          "deleted": question_id,
          "total_questions": total_questions,
      })

    except:
      abort(422)

  @app.route(BASE_URL + "/questions", methods=["POST"])
  def create_question():
    body = request.get_json()

    if not body:
      abort(400)

    search = body.get("searchTerm")

    try:
      if search:
        selection = Question.query.filter(Question.question.ilike(f"%{search}%")).order_by(Question.id)
        current_questions, _ = paginate_questions(request, selection)

        return jsonify({
            "success": True,
            "questions": current_questions,
            "total_questions": len(selection.all()),
        })

      # Add a new question
      new_question = body.get("question")
      new_answer = body.get("answer")
      category = body.get("category")
      difficulty = body.get("difficulty")

      if not (new_question and new_answer and category and difficulty):
        abort(400)

      question = Question(
          question=new_question,
          answer=new_answer,
          category=category,
          difficulty=difficulty
      )
      question.insert()

      selection = Question.query.order_by(Question.id).all()
      current_questions, total_questions = paginate_questions(request, selection)

      return jsonify({
          "success": True,
          "created": question.id,
          "questions": current_questions,
          "total_questions": total_questions,
      })

    except:
      abort(422)

  @app.route(BASE_URL + "/categories/<int:category_id>/questions")
  def get_questions_by_category(category_id):
    selection = Question.query.filter(Question.category == category_id)
    current_questions, _ = paginate_questions(request, selection)

    if not current_questions:
      abort(404)

    return jsonify({
        "success": True,
        "questions": current_questions,
        "current_category": category_id,
        "total_questions": len(selection.all()),
    })

  def return_questions_per_category(category_id):
    if category_id == 0:
      return [question.format() for question in Question.query.all()]
    else:
      return [question.format() for question in Question.query.filter(Question.category == category_id)]

  @app.route(BASE_URL + "/quizzes", methods=["POST"])
  def generate_quiz():
    body = request.get_json()
    prev_questions = body.get("previous_questions", [])
    category = body.get("quiz_category")

    if not category or "id" not in category:
      abort(400)

    category_questions = return_questions_per_category(category["id"])
    question_ids = [q["id"] for q in category_questions]

    if len(prev_questions) < len(question_ids):
      available_ids = list(set(question_ids) - set(prev_questions))
      generated_id = random.choice(available_ids)
      next_question = Question.query.filter(Question.id == generated_id).one_or_none()
      formatted_next_question = next_question.format() if next_question else None

      return jsonify({
          "success": True,
          "question": formatted_next_question,
      })

    return jsonify({
        "success": True,
        "question": "",
    })

  # Error Handlers
  @app.errorhandler(400)
  def bad_request_error(error):
    return jsonify({"success": False, "error": 400, "message": "bad request"}), 400

  @app.errorhandler(404)
  def not_found(error):
    return jsonify({"success": False, "error": 404, "message": "resource not found"}), 404

  @app.errorhandler(422)
  def unprocessable(error):
    return jsonify({"success": False, "error": 422, "message": "unprocessable"}), 422

  @app.errorhandler(500)
  def internal_error(error):
    return jsonify({"success": False, "error": 500, "message": "Internal Server Error"}), 500

  if __name__ == "__main__":
    from waitress import serve
    serve(app, host="0.0.0.0", port=8080)

  return app
