"""Tests for JavaScript/TypeScript parser."""

from pathlib import Path

from ingestion.code.models import CodeLanguage
from ingestion.code.javascript_parser import JavaScriptParser


def test_parse_regular_function():
    code = """
function greet(name) {
    return `Hello, ${name}!`;
}

export async function fetchData(url) {
    const response = await fetch(url);
    return response.json();
}
"""
    parser = JavaScriptParser()
    result = parser.parse_file(Path("example.js"), code)

    assert result.language == CodeLanguage.JAVASCRIPT
    assert len(result.functions) == 2
    assert result.functions[0].name == "greet"
    assert len(result.functions[0].parameters) == 1
    assert result.functions[1].name == "fetchData"
    assert result.functions[1].is_async


def test_parse_arrow_functions():
    code = """
const add = (a, b) => a + b;

const asyncMultiply = async (x, y) => {
    return x * y;
};

export const divide = (num, denom = 1) => num / denom;
"""
    parser = JavaScriptParser()
    result = parser.parse_file(Path("arrows.js"), code)

    assert len(result.functions) == 3
    assert result.functions[0].name == "add"
    assert len(result.functions[0].parameters) == 2
    assert result.functions[1].name == "asyncMultiply"
    assert result.functions[1].is_async
    assert result.functions[2].name == "divide"


def test_parse_class_with_methods():
    code = """
export class Calculator {
    constructor(precision) {
        this.precision = precision;
    }

    add(a, b) {
        return a + b;
    }

    async fetchResult(operation) {
        const result = await this.calculate(operation);
        return result;
    }
}
"""
    parser = JavaScriptParser()
    result = parser.parse_file(Path("calculator.js"), code)

    assert len(result.classes) == 1
    cls = result.classes[0]
    assert cls.name == "Calculator"
    assert len(cls.methods) == 3
    assert cls.methods[0].name == "constructor"
    assert cls.methods[1].name == "add"
    assert cls.methods[2].name == "fetchResult"
    assert cls.methods[2].is_async


def test_parse_typescript_file():
    code = """
interface User {
    name: string;
    age: number;
}

function processUser(user: User): string {
    return `${user.name} is ${user.age}`;
}

class UserManager extends BaseManager {
    getUser(id: number): User | null {
        return null;
    }
}
"""
    parser = JavaScriptParser()
    result = parser.parse_file(Path("types.ts"), code)

    assert result.language == CodeLanguage.TYPESCRIPT
    assert len(result.functions) == 1
    assert result.functions[0].name == "processUser"
    assert len(result.classes) == 1
    assert result.classes[0].name == "UserManager"
    assert result.classes[0].base_classes == ["BaseManager"]


def test_parse_imports():
    code = """
import React from 'react';
import { useState, useEffect } from 'react';
import * as utils from './utils';
const axios = require('axios');
const { readFile } = require('fs');
"""
    parser = JavaScriptParser()
    result = parser.parse_file(Path("imports.js"), code)

    assert len(result.imports) >= 4
    modules = [imp.module for imp in result.imports]
    assert "react" in modules
    assert "axios" in modules
    assert "fs" in modules


def test_extract_dependencies():
    code = """
import express from 'express';
import { Router } from 'express';
import axios from 'axios';
const fs = require('fs');
"""
    parser = JavaScriptParser()
    result = parser.parse_file(Path("server.js"), code)
    dependencies = parser.extract_dependencies(result)

    assert "express" in dependencies
    assert "axios" in dependencies
    assert "fs" in dependencies


def test_parse_typescript_with_decorators():
    code = """
@Component({
    selector: 'app-root'
})
export class AppComponent {
    @Input()
    title: string;

    @Output()
    onSave = new EventEmitter();

    ngOnInit(): void {
        console.log('Init');
    }
}
"""
    parser = JavaScriptParser()
    result = parser.parse_file(Path("component.ts"), code)

    assert len(result.classes) == 1
    assert result.classes[0].name == "AppComponent"
    # Methods should be extracted
    assert any(m.name == "ngOnInit" for m in result.classes[0].methods)
