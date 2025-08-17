import os
import unittest
import json
from flask_sqlalchemy import SQLAlchemy
from flaskr import create_app
from models import setup_db, Question, Category

class TriviaTestCase(unittest.TestCase):
    """Test suite for the Trivia Flask application"""

    @classmethod
    def setUpClass(cls):
        """Executed once before all tests"""
        cls.database_name = "trivia_test_db"
        cls.database_path = f"postgresql://postgres:password@localhost:5432/{cls.database_name}"
        cls.app = create_app()
        setup_db(cls.app, cls.database_path)
        cls.client = cls.app.test_client

        with cls.app.app_context():
            cls.db = SQLAlchemy()
            cls.db.init_app(cls.app)
            cls.db.create_all()

        cls.new_question = {
            "question": "Do mermaids exist?",
            "answer": "Allah knows best",
            "difficulty": 2,
            "category": "1"
        }

    def tearDown(self):
        """Executed after each test"""
        pass

    # ----------- Categories ------------
    def test_get_categories(self):
        """Test fetching all categories"""
        res = self.client().get("/categories")
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data["success"])
        self.assertIsInstance(data["categories"], dict)

    # ----------- Questions Pagination ------------
    def test_get_paginated_questions(self):
        """Test fetching paginated questions"""
        res = self.client().get("/questions")
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data["success"])
        self.assertIn("total_questions", data)
        self.assertIsInstance(data["questions"], list)

    def test_404_for_invalid_questions_page(self):
        """Test 404 error for out-of-range questions page"""
        res = self.client().get("/questions?page=9999")
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data["success"])
        self.assertEqual(data["message"], "resource not found")

    # ----------- Search ------------
    def test_search_questions_with_results(self):
        """Test search term returning results"""
        res = self.client().post("/questions", json={"searchTerm": "body"})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data["total_questions"])

    def test_search_questions_no_results(self):
        """Test search term returning no results"""
        res = self.client().post("/questions", json={"searchTerm": "asdjflkasd"})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data["total_questions"], 0)

    # ----------- Category Questions ------------
    def test_get_questions_by_category(self):
        """Test questions by category"""
        res = self.client().get("/categories/1/questions")
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data["questions"])
        self.assertTrue(data["current_category"])

    def test_404_if_category_has_no_questions(self):
        """Test error when category has no questions"""
        res = self.client().get("/categories/999/questions")
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data["success"])

    # ----------- Create / Delete Question ------------
    def test_create_new_question(self):
        """Test creating a new question"""
        res = self.client().post("/questions", json=self.new_question)
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data["success"])
        self.assertTrue(data["created"])

    def test_400_if_question_data_missing(self):
        """Test error when sending empty question data"""
        res = self.client().post("/questions")
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertFalse(data["success"])

    def test_422_if_question_creation_fails(self):
        """Test error when question creation fails"""
        res = self.client().post("/questions", json={})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 422)
        self.assertFalse(data["success"])

    def test_delete_question(self):
        """Test deleting a question"""
        # First, create a question to delete
        question = Question(question="To be deleted", answer="Answer", difficulty=1, category=1)
        question.insert()
        q_id = question.id

        res = self.client().delete(f"/questions/{q_id}")
        data = json.loads(res.data)

        deleted_question = Question.query.filter_by(id=q_id).first()

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data["success"])
        self.assertEqual(data["deleted"], q_id)
        self.assertIsNone(deleted_question)

    def test_422_if_delete_nonexistent_question(self):
        """Test deleting a non-existent question"""
        res = self.client().delete("/questions/9999")
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 422)
        self.assertFalse(data["success"])
        self.assertEqual(data["message"], "unprocessable")


# Run the tests
if __name__ == "__main__":
    unittest.main()
