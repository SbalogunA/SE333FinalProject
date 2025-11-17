// Sodiq Balogun
package org.apache.commons.lang3;

import org.apache.commons.lang3.reflect.TypeUtils;
import org.junit.Test;

import java.lang.reflect.*;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.Assert.*;

/** Added for extra coverage */

/**
 * Targeted tests to improve coverage of the public TypeUtils API while
 * exercising wildcard variance, interface chains, and type-variable substitution.
 */
public class TypeUtilsHighValueCoverageTest {

    /* ---------- helpers & dummy types ---------- */

    // Source types for wildcard variance checks
    static class Sources {
        List<Integer> ints;
        List<Number> numbers;
        List<Double> doubles;
    }

    // Target types that contain wildcards
    static class Wildcards {
        List<? extends Number> upper;
        List<? super Integer> lower;
        List<?> any;
    }

    interface A<X> { }
    interface B<Y> extends A<Y> { }
    static class C implements B<String> { }

    static class Box<T extends Number> { T v; }
    static class Holder<T extends Number> { List<T> list; }

    private static Type fieldType(Class<?> owner, String name) {
        try {
            return owner.getDeclaredField(name).getGenericType();
        } catch (NoSuchFieldException e) {
            throw new AssertionError(e);
        }
    }

    /* ---------- TEST 1: Wildcard variance via isAssignable(Type, Type) ---------- */

    /**
     * Exercises upper- and lower-bounded wildcard assignability:
     *  - List<Integer>  -> List<? extends Number>  (true)
     *  - List<Number>   -> List<? super Integer>   (true)
     *  - List<Double>   -> List<? super Integer>   (false)
     */
    @Test
    public void testIsAssignableWithWildcards() {
        final Type listOfInts     = fieldType(Sources.class, "ints");
        final Type listOfNumbers  = fieldType(Sources.class, "numbers");
        final Type listOfDoubles  = fieldType(Sources.class, "doubles");

        final Type upperNumber    = fieldType(Wildcards.class, "upper");
        final Type lowerInteger   = fieldType(Wildcards.class, "lower");

        // Upper-bounded: Integer <: Number -> assignable
        assertTrue(TypeUtils.isAssignable(listOfInts, upperNumber));

        // Lower-bounded: Number is a supertype of Integer -> assignable
        assertTrue(TypeUtils.isAssignable(listOfNumbers, lowerInteger));

        // Incompatible lower bound: Double is not a supertype of Integer
        assertFalse(TypeUtils.isAssignable(listOfDoubles, lowerInteger));
    }

    /* ---------- TEST 2: Interface chain in getTypeArguments(ParameterizedType, Class, Map) ---------- */

    /**
     * C implements B<String>, and B<Y> extends A<Y>.
     * Resolve the mapping for A's type variable through the chain using the
     * ParameterizedType from C's implemented interface.
     */
    @Test
    public void testGetTypeArgumentsAcrossInterfaceChain() {
        // Extract the parameterized interface B<String> from C
        final Type gi = C.class.getGenericInterfaces()[0];
        assertTrue("expected ParameterizedType", gi instanceof ParameterizedType);

        // Resolve for the super-interface A<?>
        Map<TypeVariable<?>, Type> args =
                TypeUtils.getTypeArguments((ParameterizedType) gi);

        // A has a single type variable <X>
        TypeVariable<?> aVar = A.class.getTypeParameters()[0];
        assertNotNull("mapping produced", args);
        assertEquals("X -> String", String.class, args.get(aVar));
    }
}
