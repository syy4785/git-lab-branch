#include <middleend/visitor/codegen/ast_codegen.h>

namespace ME
{
    namespace
    {
        std::array<DataType, FE::AST::maxTypeIdx + 1> at2dt = []() {
            std::array<DataType, FE::AST::maxTypeIdx + 1> ret{};
            ret.fill(DataType::UNK);

            ret[static_cast<size_t>(FE::AST::Type_t::UNK)]   = DataType::UNK;
            ret[static_cast<size_t>(FE::AST::Type_t::VOID)]  = DataType::VOID;
            ret[static_cast<size_t>(FE::AST::Type_t::BOOL)]  = DataType::I1;
            ret[static_cast<size_t>(FE::AST::Type_t::INT)]   = DataType::I32;
            ret[static_cast<size_t>(FE::AST::Type_t::LL)]    = DataType::I32;  // treat as I32
            ret[static_cast<size_t>(FE::AST::Type_t::FLOAT)] = DataType::F32;

            return ret;
        }();
    }  // namespace

    DataType ASTCodeGen::convert(FE::AST::Type* at)
    {
        if (!at) return DataType::UNK;
        if (at->getTypeGroup() == FE::AST::TypeGroup::POINTER) return DataType::PTR;
        return at2dt[static_cast<size_t>(at->getBaseType())];
    }

    // 辅助函数：将表达式作为右值访问（确保加载值）
    // 这个函数确保变量引用会生成load指令
    static void visitAsRValue(ASTCodeGen* cg, FE::AST::ExprNode& expr, Module* m)
    {
        FE::AST::LeftValExpr* lv = dynamic_cast<FE::AST::LeftValExpr*>(&expr);
        bool oldIsLval = false;
        
        if (lv) {
            oldIsLval = lv->isLval;
            lv->isLval = false;  // 强制作为右值处理
        }
        
        apply(*cg, expr, m);
        
        if (lv) {
            lv->isLval = oldIsLval;  // 恢复原值
        }
    }

    struct UnaryOperators
    {
        static void addInt(ASTCodeGen* codegen, size_t srcReg)
        {
            (void)codegen;
            (void)srcReg;
        }
        static void subInt(ASTCodeGen* codegen, size_t srcReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* neg  = codegen->createArithmeticI32Inst_ImmeLeft(Operator::SUB, 0, srcReg, dest);
            codegen->insert(neg);
        }
        static void notInt(ASTCodeGen* codegen, size_t srcReg)
        {
            size_t    dest    = codegen->getNewRegId();
            IcmpInst* notInst = codegen->createIcmpInst_ImmeRight(ICmpOp::EQ, srcReg, 0, dest);
            codegen->insert(notInst);
        }

        static void addFloat(ASTCodeGen* codegen, size_t srcReg)
        {
            (void)codegen;
            (void)srcReg;
        }
        static void subFloat(ASTCodeGen* codegen, size_t srcReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* neg  = codegen->createArithmeticF32Inst_ImmeLeft(Operator::FSUB, 0.0f, srcReg, dest);
            codegen->insert(neg);
        }
        static void notFloat(ASTCodeGen* codegen, size_t srcReg)
        {
            size_t    dest    = codegen->getNewRegId();
            FcmpInst* notInst = codegen->createFcmpInst_ImmeRight(FCmpOp::OEQ, srcReg, 0.0f, dest);
            codegen->insert(notInst);
        }
    };

    struct BinaryOperators
    {
        static void addInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* add  = codegen->createArithmeticI32Inst(Operator::ADD, lhsReg, rhsReg, dest);
            codegen->insert(add);
        }
        static void subInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* sub  = codegen->createArithmeticI32Inst(Operator::SUB, lhsReg, rhsReg, dest);
            codegen->insert(sub);
        }
        static void mulInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* mul  = codegen->createArithmeticI32Inst(Operator::MUL, lhsReg, rhsReg, dest);
            codegen->insert(mul);
        }
        static void divInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* div  = codegen->createArithmeticI32Inst(Operator::DIV, lhsReg, rhsReg, dest);
            codegen->insert(div);
        }
        static void modInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* mod  = codegen->createArithmeticI32Inst(Operator::MOD, lhsReg, rhsReg, dest);
            codegen->insert(mod);
        }
        static void gtInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            IcmpInst* gt   = codegen->createIcmpInst(ICmpOp::SGT, lhsReg, rhsReg, dest);
            codegen->insert(gt);
        }
        static void geInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            IcmpInst* ge   = codegen->createIcmpInst(ICmpOp::SGE, lhsReg, rhsReg, dest);
            codegen->insert(ge);
        }
        static void ltInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            IcmpInst* lt   = codegen->createIcmpInst(ICmpOp::SLT, lhsReg, rhsReg, dest);
            codegen->insert(lt);
        }
        static void leInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            IcmpInst* le   = codegen->createIcmpInst(ICmpOp::SLE, lhsReg, rhsReg, dest);
            codegen->insert(le);
        }
        static void eqInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            IcmpInst* eq   = codegen->createIcmpInst(ICmpOp::EQ, lhsReg, rhsReg, dest);
            codegen->insert(eq);
        }
        static void neqInt(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            IcmpInst* neq  = codegen->createIcmpInst(ICmpOp::NE, lhsReg, rhsReg, dest);
            codegen->insert(neq);
        }

        static void addFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* add  = codegen->createArithmeticF32Inst(Operator::FADD, lhsReg, rhsReg, dest);
            codegen->insert(add);
        }
        static void subFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* sub  = codegen->createArithmeticF32Inst(Operator::FSUB, lhsReg, rhsReg, dest);
            codegen->insert(sub);
        }
        static void mulFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* mul  = codegen->createArithmeticF32Inst(Operator::FMUL, lhsReg, rhsReg, dest);
            codegen->insert(mul);
        }
        static void divFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t          dest = codegen->getNewRegId();
            ArithmeticInst* div  = codegen->createArithmeticF32Inst(Operator::FDIV, lhsReg, rhsReg, dest);
            codegen->insert(div);
        }
        static void modFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            (void)codegen;
            (void)lhsReg;
            (void)rhsReg;
            ERROR("Float modulo not supported");
        }
        static void gtFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            FcmpInst* gt   = codegen->createFcmpInst(FCmpOp::OGT, lhsReg, rhsReg, dest);
            codegen->insert(gt);
        }
        static void geFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            FcmpInst* ge   = codegen->createFcmpInst(FCmpOp::OGE, lhsReg, rhsReg, dest);
            codegen->insert(ge);
        }
        static void ltFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            FcmpInst* lt   = codegen->createFcmpInst(FCmpOp::OLT, lhsReg, rhsReg, dest);
            codegen->insert(lt);
        }
        static void leFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            FcmpInst* le   = codegen->createFcmpInst(FCmpOp::OLE, lhsReg, rhsReg, dest);
            codegen->insert(le);
        }
        static void eqFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            FcmpInst* eq   = codegen->createFcmpInst(FCmpOp::OEQ, lhsReg, rhsReg, dest);
            codegen->insert(eq);
        }
        static void neqFloat(ASTCodeGen* codegen, size_t lhsReg, size_t rhsReg)
        {
            size_t    dest = codegen->getNewRegId();
            FcmpInst* neq  = codegen->createFcmpInst(FCmpOp::ONE, lhsReg, rhsReg, dest);
            codegen->insert(neq);
        }
    };

    void ASTCodeGen::handleUnaryCalc(
        FE::AST::ExprNode& node, FE::AST::Operator uop, DataType expectedType, Module* m)
    {
        using UnaryOpFunc                                           = void (*)(ASTCodeGen*, size_t);
        static std::map<FE::AST::Operator, UnaryOpFunc> unaryIntOps = {
            {FE::AST::Operator::ADD, UnaryOperators::addInt},
            {FE::AST::Operator::SUB, UnaryOperators::subInt},
            {FE::AST::Operator::NOT, UnaryOperators::notInt},
        };
        static std::map<FE::AST::Operator, UnaryOpFunc> unaryFloatOps = {
            {FE::AST::Operator::ADD, UnaryOperators::addFloat},
            {FE::AST::Operator::SUB, UnaryOperators::subFloat},
            {FE::AST::Operator::NOT, UnaryOperators::notFloat},
        };

        // 关键修复：使用辅助函数确保操作数被当作右值处理
        visitAsRValue(this, node, m);
        size_t srcReg = getMaxReg();
        
        // 确保curBlock有效
        if (!curBlock) enterBlock(createBlock());

        DataType srcType = convert(node.attr.val.value.type);

        if (srcType == DataType::I1)
        {
            auto convInsts = createTypeConvertInst(srcType, DataType::I32, srcReg);
            for (auto& inst : convInsts) insert(inst);
            srcReg  = getMaxReg();
            srcType = DataType::I32;
        }

        ASSERT(srcType == DataType::I32 || srcType == DataType::F32);

        UnaryOpFunc opFunc = nullptr;
        if (srcType == DataType::I32)
            opFunc = unaryIntOps[uop];
        else if (srcType == DataType::F32)
            opFunc = unaryFloatOps[uop];
        else
            ERROR("Unary op type not supported");

        if (!opFunc) ERROR("Unary op not supported");

        opFunc(this, srcReg);

        size_t resultReg  = getMaxReg();
        DataType resultTy = (uop == FE::AST::Operator::NOT) ? DataType::I1 : srcType;

        if (expectedType == DataType::UNK) expectedType = resultTy;

        if (resultTy != expectedType)
        {
            auto convInsts = createTypeConvertInst(resultTy, expectedType, resultReg);
            for (auto& inst : convInsts) insert(inst);
        }
    }

    DataType promoteType(DataType t1, DataType t2)
    {
        if (t1 == DataType::F32 || t2 == DataType::F32) return DataType::F32;
        if (t1 == DataType::I32 || t2 == DataType::I32) return DataType::I32;
        return DataType::I1;
    }

    void ASTCodeGen::handleBinaryCalc(
        FE::AST::ExprNode& lhs, FE::AST::ExprNode& rhs, FE::AST::Operator bop, Block* /*block*/, Module* m)
    {
        using BinaryOpFunc                                            = void (*)(ASTCodeGen*, size_t, size_t);
        static std::map<FE::AST::Operator, BinaryOpFunc> binaryIntOps = {
            {FE::AST::Operator::ADD, BinaryOperators::addInt},
            {FE::AST::Operator::SUB, BinaryOperators::subInt},
            {FE::AST::Operator::MUL, BinaryOperators::mulInt},
            {FE::AST::Operator::DIV, BinaryOperators::divInt},
            {FE::AST::Operator::MOD, BinaryOperators::modInt},
            {FE::AST::Operator::GT, BinaryOperators::gtInt},
            {FE::AST::Operator::GE, BinaryOperators::geInt},
            {FE::AST::Operator::LT, BinaryOperators::ltInt},
            {FE::AST::Operator::LE, BinaryOperators::leInt},
            {FE::AST::Operator::EQ, BinaryOperators::eqInt},
            {FE::AST::Operator::NEQ, BinaryOperators::neqInt},
        };
        static std::map<FE::AST::Operator, BinaryOpFunc> binaryFloatOps = {
            {FE::AST::Operator::ADD, BinaryOperators::addFloat},
            {FE::AST::Operator::SUB, BinaryOperators::subFloat},
            {FE::AST::Operator::MUL, BinaryOperators::mulFloat},
            {FE::AST::Operator::DIV, BinaryOperators::divFloat},
            {FE::AST::Operator::MOD, BinaryOperators::modFloat},
            {FE::AST::Operator::GT, BinaryOperators::gtFloat},
            {FE::AST::Operator::GE, BinaryOperators::geFloat},
            {FE::AST::Operator::LT, BinaryOperators::ltFloat},
            {FE::AST::Operator::LE, BinaryOperators::leFloat},
            {FE::AST::Operator::EQ, BinaryOperators::eqFloat},
            {FE::AST::Operator::NEQ, BinaryOperators::neqFloat},
        };

        // 关键修复：使用辅助函数确保lhs和rhs被当作右值处理（需要加载值）
        // 这对于比较操作（如 x==257）中的变量引用是必须的
        visitAsRValue(this, lhs, m);
        size_t lhsReg = getMaxReg();
        
        visitAsRValue(this, rhs, m);
        size_t rhsReg = getMaxReg();
        
        // 确保curBlock有效
        if (!curBlock) enterBlock(createBlock());

        DataType lhsType = convert(lhs.attr.val.value.type);
        DataType rhsType = convert(rhs.attr.val.value.type);
        ASSERT(lhsType == DataType::I1 || lhsType == DataType::I32 || lhsType == DataType::F32);
        ASSERT(rhsType == DataType::I1 || rhsType == DataType::I32 || rhsType == DataType::F32);
        DataType pType = promoteType(lhsType, rhsType);

        if (pType == DataType::I1)
        {
            auto lhsConvInsts = createTypeConvertInst(pType, DataType::I32, lhsReg);
            for (auto& inst : lhsConvInsts) insert(inst);
            lhsReg = getMaxReg();

            auto rhsConvInsts = createTypeConvertInst(pType, DataType::I32, rhsReg);
            for (auto& inst : rhsConvInsts) insert(inst);
            rhsReg = getMaxReg();

            pType = DataType::I32;
        }
        else if (lhsType != pType)
        {
            auto convInsts = createTypeConvertInst(lhsType, pType, lhsReg);
            for (auto& inst : convInsts) insert(inst);
            lhsReg = getMaxReg();
        }
        else if (rhsType != pType)
        {
            auto convInsts = createTypeConvertInst(rhsType, pType, rhsReg);
            for (auto& inst : convInsts) insert(inst);
            rhsReg = getMaxReg();
        }

        BinaryOpFunc opFunc = nullptr;
        if (pType == DataType::I32)
            opFunc = binaryIntOps[bop];
        else if (pType == DataType::F32)
            opFunc = binaryFloatOps[bop];
        else
            ERROR("Binary op type not supported");

        if (!opFunc) ERROR("Binary op not supported");
        opFunc(this, lhsReg, rhsReg);
    }
}  // namespace ME